"""Exercise staging on private paths. Real activation runs only in a VM."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

source = Path(__file__).resolve().parents[2] / "coreos"
with TemporaryDirectory() as directory:
    lab = Path(directory)
    root = lab / "settings"
    root.mkdir()
    (lab / "bin").mkdir()
    marker = lab/"booted"
    marker.write_text("1")
    ports = ["enp700s0", "enp701s0"]
    for name in ports:
        (lab/name).mkdir()
        (lab/name/"type").write_text("1\n")
    for tool in ("nmcli", "restorecon"):
        stub = lab/"bin"/tool
        stub.write_text("""#!/usr/bin/env bash
set -eu
if [[ ${0##*/} == nmcli ]]; then
    [[ $1 == --offline && $2 == connection && $3 == modify && $4 == connection.id ]]
    grep -Fxq "id=$5"
    [[ $INVALID != "$5" ]]
fi
""")
        stub.chmod(0o755)
    script=(source/"strix-network-bond").read_text()
    script=script.replace('PATH=/usr/bin:/usr/sbin','PATH="$LAB/bin:/usr/bin:/usr/sbin"')
    script=script.replace("$EUID == 0","1 == 1").replace("/etc/NetworkManager/system-connections",str(root))
    for current,new in (("/usr/share/strix",source),("/usr/share/fedora-strix/sequence",marker),
                        ("/run/ostree-booted",marker),("/run/ostree-live",lab/"no-live"),
                        ("/sys/class/net",lab),("/run/strix-network-bond.lock",lab/"lock")):
        script=script.replace(current,str(new))
    def files():
        return {file.name:file.read_bytes() for file in root.iterdir()}

    def change(mode, names=ports, invalid="", ok=True):
        before=files()
        ret=subprocess.run(["bash","-c",script,"--",mode,*names],capture_output=True,timeout=10,
                           env=dict(LAB=directory,INVALID=invalid))
        assert (ret.returncode==0)==ok,(mode,names,ret)
        if not ok:
            assert files()==before
        print("PASS network",mode,names,invalid,"staged" if ok else "refused")

    change("on", [], ok=False)
    for name in (*ports, "enp999s0"):
        d=lab/name/"device"
        d.mkdir(parents=True)
        (d/"vendor").write_text("0x10ec")
        (d/"device").write_text("0x8127")
        (d/"driver").symlink_to("/sys/bus/pci/drivers/r8169")
        (lab/name/"carrier").write_text("1")
    change("on", [], ok=False)
    (lab/"enp999s0/device/device").write_text("0x8125")
    change("lacp",[ports[0]]*2,ok=False)
    change("lacp",["../x",ports[1]],ok=False)
    change("lacp",["enp8s0",ports[1]],ok=False)
    change("lacp",invalid="strix-enp701s0",ok=False)
    other=root/"unrelated.nmconnection"
    other.write_text("local configuration")
    change("lacp")
    active=files()
    assert len(active)==4 and active["strix-bond.nmconnection"]==(source/"strix-bond.nm").read_bytes()
    for name in ports:
        p=root/("strix-"+name+".nmconnection")
        assert p.read_text()==(source/"strix-port.nm").read_text().replace("@PORT@",name)
        assert p.stat().st_mode & 0o777 == 0o600
    change("lacp")
    assert files()==active
    change("dhcp")
    assert "strix-bond.nmconnection" not in files()
    assert b"autoconnect=true" in files()["strix-enp700s0.nmconnection"]
    assert b"autoconnect=false" in files()["strix-enp701s0.nmconnection"]
    change("lacp",names=ports[::-1])
    change("lacp")
    assert files()==active
    change("off", [])
    assert b"autoconnect=true" in files()["strix-enp700s0.nmconnection"]
    (lab/ports[0]/"carrier").write_text("0")
    change("off", [])
    assert b"autoconnect=true" in files()["strix-enp701s0.nmconnection"]
    assert b"autoconnect=false" in files()["strix-enp700s0.nmconnection"]
    change("on", [])
    assert files()==active
    (lab/ports[0]/"device/vendor").write_text("0x1234")
    change("off", [], ok=False)
    p=root/"strix-enp700s0.nmconnection"
    p.write_text("local changes")
    change("dhcp",ok=False)
    p.unlink()
    p.symlink_to(other)
    change("dhcp",ok=False)
    assert other.read_text()=="local configuration"
