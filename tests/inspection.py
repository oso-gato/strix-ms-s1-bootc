"""Read-only hardware report tests. All device fields are synthetic."""
import ast
import contextlib
import copy
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest.mock

folder = Path(__file__).resolve().parents[1] / "coreos"
ast.parse((folder/"inspect_strix.py").read_text(), feature_version=(3, 9))
sys.path.insert(0, str(folder))
import inspect_strix as app
assert Path(app.__file__).parent.resolve() == folder
batch = 0


def verify(raw, want, success):
    global batch
    out = io.StringIO()
    payload = io.TextIOWrapper(io.BytesIO(json.dumps(raw).encode()))
    args = ["inspect_strix.py", "--inventory", "EXAMPLE/example"]
    with contextlib.ExitStack() as stack:
        stack.enter_context(contextlib.redirect_stdout(out))
        stack.enter_context(unittest.mock.patch.object(app.strix_usb, "operator", return_value=(ids, None, ())))
        stack.enter_context(unittest.mock.patch.object(sys, "stdin", payload))
        stack.enter_context(unittest.mock.patch.object(sys, "argv", args))
        try:
            app.main()
            assert success
        except ValueError as e:
            assert not success
            print(e)
    result = out.getvalue()
    assert want in result, (result, want)
    assert all(x not in result for x in [system_serial,data_serial,"FORBIDDEN","abc999","/dev/"]),result
    batch += 1
    return result


system_serial, data_serial = "LAB_SYSTEM","LAB_DATA"
ids = dict(system=app.strix_usb.drive_id(system_serial),data=app.strix_usb.drive_id(data_serial))
base = {"type":"disk","pttype":"gpt","ro":False,"rm":False,"log-sec":512,"mountpoints":[None]}
system = dict(base,path="/dev/nvme1n1",serial=system_serial,size=2000398934016,
              children=[{"type":"part","mountpoints":["/boot"]},{"type":"part","mountpoints":["/sysroot","/","/var"]}])
data = dict(base,path="/dev/nvme0n1",serial=data_serial,size=4000787030016,children=[])
for p in json.loads(app.strix_usb.strix_data.plan(ids["data"]))["parts"]:
    index = p.pop('n')
    target = p.pop('target')
    if index == 4:
        p["size"] = data["size"]-p["start"]*512-1024**2
    data["children"].append(dict(p,partn=index,path=data["path"]+f"p{index}",type="part",ro=False,
        mountpoints=[target],fstype="xfs",fsavail=12*2**30))
cfg = dict(blockdevices=[data,system,dict(type="loop",uuid="FORBIDDEN",mountpoints=["/FORBIDDEN"])])
verify(cfg,"Warning",True)
data["children"][2]["mountpoints"].append("/etc/libvirt")
assert "Warning" not in verify(cfg,"12.0 GiB free",True)
data["children"][2]["mountpoints"] = ["/etc/libvirt/qemu","/etc/libvirt/storage","/var/lib/libvirt"]
data["children"].reverse()
assert "Warning" not in verify(cfg,"four XFS mounts",True)
data["children"].reverse()
for title,change in [("Expected exactly one",dict(serial="abc999")),("capacity",dict(size=2000000000000)),
                      ("capacity",{"log-sec":4096}),("capacity",dict(ro=True)),
                      ("four-partition",dict(children=[])),
                      ("three-volume",dict(children=[dict(partlabel=l) for l in ["noir-home","noir-containers","noir-log"]]))]:
    test=copy.deepcopy(cfg)
    test["blockdevices"][0].update(change)
    verify(test,title,False)
for i,change in [(0,dict(start=0)),(1,dict(size=750*2**30)),(2,dict(label="FORBIDDEN")),
                 (3,dict(size=123)),(0,dict(children=[system])),(2,dict(uuid="FORBIDDEN")),
                 (1,dict(mountpoints=["/FORBIDDEN"])),(2,dict(ro=True)),(0,dict(fstype="ext4"))]:
    test=copy.deepcopy(cfg)
    test["blockdevices"][0]["children"][i].update(change)
    verify(test,"exclusively" if "mountpoints" in change else "Check data",False)
for external,message in [(dict(uuid=data["children"][0]["uuid"]),"Check data"),
                          (dict(mountpoints=["/var/home"]),"exclusively"),(data,"Expected exactly one")]:
    extra=copy.deepcopy(cfg)
    extra["blockdevices"].append(dict({"type":"disk","path":"/dev/test"},**external))
    verify(extra,message,False)
for raw in [b'',b'{} FORBIDDEN',b'FORBIDDEN'*400000,b'\xff']:
    r=subprocess.run([sys.executable,'-B',folder/'inspect_strix.py','--inventory','EXAMPLE/example'],
        input=raw,capture_output=True)
    assert r.returncode and b"FORBIDDEN" not in r.stderr and b"Traceback" not in r.stderr
    batch += 1
print('PASS',batch,'read-only layout and redaction checks with both mount conventions')


# Run the exact report against a private sysfs fixture. The report
# intentionally has no runtime flag for choosing an alternate sysfs.
with tempfile.TemporaryDirectory() as scratch:
    net = Path(scratch) / "net"
    net.mkdir()
    driver = Path(scratch) / "r8169"
    driver.mkdir()
    source = (folder / "inspect-ports").read_text()
    assert source.count("net=/sys/class/net") == 1
    source = source.replace("net=/sys/class/net", 'net="$1"')

    def port(name, active=True, speed=None, rtl=True):
        dev = net / name
        pci = dev / "device"
        pci.mkdir(parents=True)
        (dev / "type").write_text("1\n")
        (dev / "address").write_text("FORBIDDEN\n")
        (dev / "carrier").write_text(str(int(active)))
        if speed:
            (dev / "speed").write_text(str(speed))
        if rtl:
            (pci / "vendor").write_text("0x10ec\n")
            (pci / "device").write_text("0x8127\n")
            (pci / "driver").symlink_to(driver, target_is_directory=True)
        return dev

    def report(ports, rtl):
        run = subprocess.run(["bash", "-s", "--", str(net)], input=source,
                             text=True, capture_output=True)
        assert run.returncode == int(rtl != 2), run.stderr
        assert f"{ports} wired interface(s) with a device, including {rtl} RTL8127" in run.stdout
        assert "FORBIDDEN" not in run.stdout and "wlan" not in run.stdout
        return run.stdout

    port("wlan0", rtl=False).joinpath("wireless").mkdir()
    (net / "bond0" / "bonding").mkdir(parents=True)
    (net / "lo").mkdir()
    report(0, 0)
    a = port("enp1s0", speed=2500)
    assert "2500 Mb/s" in report(1, 1)
    b = port("enp2s0", active=False, speed=-1)
    ordinary = report(2, 2)
    assert "no carrier · speed unknown" in ordinary and "r8169" in ordinary
    port("eth0", speed=1000, rtl=False)
    assert "1000 Mb/s" in report(3, 2)
    for slot in (a, b):
        (slot / "master").symlink_to(net / "bond0", target_is_directory=True)
    assert report(3, 2).count("· bonded") == 2
    port("enp3s0", speed=10000)
    assert "10000 Mb/s" in report(4, 3)
print("PASS Ethernet count, link speeds, bond membership, extra port and missing controller")
