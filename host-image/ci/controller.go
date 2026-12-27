// Standalone test tailnet confined to the disposable CI worker. This
// program and its policy are never copied into an image or an installer.
package main

import (
	"log"
	"net/http"
	"net/netip"
	"slices"
	"testing"
	"time"

	"tailscale.com/tailcfg"
	"tailscale.com/tstest/integration"
	"tailscale.com/tstest/integration/testcontrol"
	"tailscale.com/types/key"
	"tailscale.com/types/logger"
)

// The test relay needs a testing.TB for port allocation and cleanup.
// Exiting the process closes all sockets.
type lab struct{ *testing.T }

func (*lab) Cleanup(func())            {}
func (*lab) Helper()                   {}
func (*lab) Name() string              { return "strix lab" }
func (*lab) Fatal(a ...any)            { log.Fatal(a...) }
func (*lab) Fatalf(f string, a ...any) { log.Fatalf(f, a...) }
func (*lab) Logf(f string, a ...any)   { log.Printf(f, a...) }

func main() {
	const bind = "127.0.0.1:9911"
	control := &testcontrol.Server{
		DERPMap:         integration.RunDERPAndSTUN(new(lab), logger.Discard, "127.0.0.1"),
		ExplicitBaseURL: "http://" + bind,
		SSHPolicy: &tailcfg.SSHPolicy{Rules: []*tailcfg.SSHRule{{
			Principals: []*tailcfg.SSHPrincipal{{Any: true}},
			SSHUsers:   map[string]string{"core": "core"},
			Action:     &tailcfg.SSHAction{Accept: true, AllowLocalPortForwarding: true},
		}}},
	}
	go watchRoutes(control)
	log.Printf("listening on %s", bind)
	log.Fatal(http.ListenAndServe(bind, control))
}

// Simulate the administrator approving both default routes only while
// Strix offers them. Any subnet advertisement fails the isolated test.
func watchRoutes(c *testcontrol.Server) {
	v4 := netip.MustParsePrefix("0.0.0.0/0")
	v6 := netip.MustParsePrefix("::/0")
	approved := make(map[key.NodePublic]bool)
	for range time.Tick(250 * time.Millisecond) {
		for _, n := range c.AllNodes() {
			if !n.Hostinfo.Valid() {
				continue
			}
			r := n.Hostinfo.RoutableIPs().AsSlice()
			if len(r) != 0 && (n.Hostinfo.Hostname() != "strix" || len(r) != 2 || !slices.Contains(r, v4) || !slices.Contains(r, v6)) {
				log.Fatal("unexpected route in the test network")
			}
			on := len(r) != 0
			if approved[n.Key] != on {
				c.SetSubnetRoutes(n.Key, slices.Clone(r))
				approved[n.Key] = on
				log.Printf("lab exit approval %t", on)
			}
		}
	}
}
