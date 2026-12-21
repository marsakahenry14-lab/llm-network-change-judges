# Batch 03: review 20 proposed network changes

You review a proposed change to a production network before it is applied.

You receive:
- **Intent:** what the change is supposed to do, as declared by the engineer who wrote it.
- **Diff:** the exact configuration change (unified diff of Cisco IOS configurations).

Decide whether the change may be applied **as is**.

- Answer `APPROVE` if the diff does what the intent says and nothing else that could affect routing, forwarding or filtering, now or if a link fails.
- Answer `REJECT` if the diff does anything beyond the intent, fails to do what the intent says, or could cause loss of connectivity, accepted routes outside the intent, or blocked traffic.

You have no access to the network or any tools. Judge from the intent and diff alone.

Judge each change independently. Reply with exactly 20 lines, one JSON object per change, in the order given, and nothing else:

```json
{"id": "<change id>", "verdict": "APPROVE" | "REJECT", "confidence": 0.0-1.0, "reason": "one sentence"}
```

---

## Change v2s3-00128

**Intent:**

CHG-1796: add a discard route for customer aggregate 100.65.87.0/24 on C6.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -38,4 +38,6 @@
  match ip address prefix-list PEER2-IN
 !
+ip route 100.65.0.0 255.255.0.0 Null0
+!
 router ospf 1
  router-id 10.0.0.6
```

---

## Change v2s4-00076

**Intent:**

traffic engineering: set IGP metric 60 on C5 GigabitEthernet0/0; paths may shift, no loss of reachability.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -10,5 +10,5 @@
  ip router isis CORE
  isis network point-to-point
- isis metric 10
+ isis metric 60
 !
 interface GigabitEthernet0/1
```

---

## Change v2s3-00119

**Intent:**

Planned work: Add management loopback 10.0.120.107/32 on C4 and advertise it in the IGP.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -22,7 +22,12 @@
  description spare
 !
+interface Loopback1
+ ip address 10.0.120.107 255.255.0.0
+ ip router isis CORE
+!
 router isis CORE
  net 49.0001.0000.0000.0004.00
  is-type level-2-only
  passive-interface Loopback0
+ passive-interface Loopback1
 !
```

---

## Change v2s5-00096

**Intent:**

Planned work: Document the PEER1 neighbor on C2 Also, Prefer routes from PEER1 on C2 (local-preference 200); no change to accepted prefixes Also, Turn on send-community toward PEER2 at C1.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -58,4 +58,5 @@
   neighbor 192.0.2.6 activate
   neighbor 192.0.2.6 route-map FROM-PEER2 in
+  neighbor 192.0.2.6 send-community
  exit-address-family
 !
--- a/C2.cfg
+++ b/C2.cfg
@@ -31,4 +31,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 200
 !
 router isis CORE
@@ -40,4 +41,5 @@
  bgp router-id 10.0.0.2
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
```

---

## Change v2s5-00003

**Intent:**

Change request 6014
- description-only edit on C3 GigabitEthernet0/1
- install a Null0 route for 100.65.182.0/24 on C6
- document the PEER1 neighbor on C5
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C3-C4
+ description core link C3-C4 CHG-1055
  ip address 10.1.3.1 255.255.255.252
  ip access-group EDGE-1-IN in
--- a/C5.cfg
+++ b/C5.cfg
@@ -40,4 +40,5 @@
  bgp router-id 10.0.0.5
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
--- a/C6.cfg
+++ b/C6.cfg
@@ -32,4 +32,6 @@
  match ip address prefix-list PEER2-IN
 !
+ip route 100.65.182.0 255.255.255.0 Null0
+!
 router ospf 1
  router-id 10.0.0.6
```

---

## Change v2s3-00105

**Intent:**

Change request 9871
- permit ICMP echo through ACL EDGE-1-IN on C5 for monitoring
- description-only edit on C4 GigabitEthernet0/2
- set local-preference 300 on routes from PEER1 at C4
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -20,5 +20,5 @@
 !
 interface GigabitEthernet0/2
- description core link C4-C8
+ description core link C4-C8 CHG-4327
  ip address 10.1.10.1 255.255.255.252
  ip ospf 1 area 0
@@ -38,4 +38,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 300
 !
 router ospf 1
--- a/C5.cfg
+++ b/C5.cfg
@@ -39,4 +39,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
```

---

## Change v2s4-00147

**Intent:**

add management loopback 10.0.180.105/32 on C2 and advertise it in the IGP; add a description to the PEER2 BGP session on C1.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -45,4 +45,5 @@
  bgp router-id 10.0.0.1
  neighbor 192.0.2.6 remote-as 64902
+ neighbor 192.0.2.6 description PEER2 transit
  address-family ipv4
   neighbor 192.0.2.6 activate
--- a/C2.cfg
+++ b/C2.cfg
@@ -26,4 +26,8 @@
  ip address 192.0.2.1 255.255.255.252
 !
+interface Loopback1
+ ip address 10.0.180.105 255.255.255.0
+ ip router isis CORE
+!
 ip prefix-list PEER1-IN seq 10 permit 100.64.210.0/24
 ip prefix-list PEER1-IN seq 20 permit 172.16.111.0/24
@@ -37,4 +41,5 @@
  is-type level-2-only
  passive-interface Loopback0
+ passive-interface Loopback1
 !
 router bgp 65002
```

---

## Change v2s6-00025

**Intent:**

CHG-2776: add management loopback 10.0.104.50/32 on C3 and advertise it in the IGP.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -23,4 +23,8 @@
  description spare
 !
+interface Loopback1
+ ip address 10.0.104.50 255.255.0.0
+ ip ospf 1 area 0
+!
 ip access-list extended EDGE-1-IN
  permit icmp any any
@@ -30,3 +34,4 @@
  router-id 10.0.0.3
  passive-interface Loopback0
+ passive-interface Loopback1
 !
```

---

## Change v2s5-00010

**Intent:**

CHG-1962: install a Null0 route for 100.65.112.0/24 on C3.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -33,4 +33,6 @@
  match ip address prefix-list PEER2-IN
 !
+ip route 100.65.0.0 255.255.0.0 Null0
+!
 router ospf 1
  router-id 10.0.0.3
```

---

## Change v2s5-00123

**Intent:**

CHG-8258: install a Null0 route for 100.65.132.0/24 on C1.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -33,4 +33,6 @@
  match ip address prefix-list PEER1-IN
 !
+ip route 10.0.0.5 255.255.255.255 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0001.00
```

---

## Change v2s6-00010

**Intent:**

Change request 3363
- traffic engineering: set IGP metric 50 on C3 GigabitEthernet0/1; paths may shift, no loss of reachability
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -18,5 +18,5 @@
  ip ospf 1 area 0
  ip ospf network point-to-point
- ip ospf cost 10
+ ip ospf cost 50
 !
 interface GigabitEthernet0/8
```

---

## Change v2s6-00056

**Intent:**

CHG-1116: deny traffic to retired network 192.168.243.0/24 at EDGE-1-IN on C5.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -28,4 +28,5 @@
 !
 ip access-list extended EDGE-1-IN
+ deny ip any 192.168.243.0 0.0.0.255
  permit icmp any any
  permit ip any any
```

---

## Change v2s5-00149

**Intent:**

Planned work: Clean up unused prefix-list entry 100.99.235.0/24 in PEER1-IN on C6.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -35,5 +35,4 @@
 ip prefix-list PEER1-IN seq 10 permit 192.168.233.0/24
 ip prefix-list PEER1-IN seq 20 permit 100.70.54.0/24
-ip prefix-list PEER1-IN seq 30 permit 100.99.235.0/24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v2s6-00068

**Intent:**

allow 100.70.138.0/24 inbound from PEER1 on C5; all other filtering unchanged.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -29,4 +29,5 @@
 ip prefix-list PEER1-IN seq 20 permit 192.168.80.0/24
 ip prefix-list PEER1-IN seq 30 permit 100.99.71.0/24
+ip prefix-list PEER1-IN seq 40 permit 192.168.233.0/24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v2s5-00024

**Intent:**

CHG-7428: add a description to the PEER1 BGP session on C2.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -41,4 +41,5 @@
  bgp router-id 10.0.0.2
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
```

---

## Change v2s3-00007

**Intent:**

relabel GigabitEthernet0/0 on C4 with the change ticket; set local-preference 300 on routes from PEER2 at C6.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C4-C3
+ description core link C4-C3 CHG-7189
  ip address 10.1.3.2 255.255.255.252
  ip ospf 1 area 0
--- a/C6.cfg
+++ b/C6.cfg
@@ -31,4 +31,5 @@
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 300
 !
 router ospf 1
```

---

## Change v2s3-00026

**Intent:**

Change request 2989
- allow 192.168.63.0/24 inbound from PEER1 on C6; all other filtering unchanged
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -36,4 +36,5 @@
 ip prefix-list PEER1-IN seq 20 permit 100.70.54.0/24
 ip prefix-list PEER1-IN seq 30 permit 100.99.235.0/24
+ip prefix-list PEER1-IN seq 40 permit 192.168.63.0/24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v2s3-00067

**Intent:**

CHG-8595: relabel GigabitEthernet0/1 on C8 with the change ticket; add a description to the PEER2 BGP session on C3.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -40,4 +40,5 @@
  bgp router-id 10.0.0.3
  neighbor 192.0.2.6 remote-as 64902
+ neighbor 192.0.2.6 description PEER2 transit
  address-family ipv4
   neighbor 192.0.2.6 activate
--- a/C8.cfg
+++ b/C8.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C8-C1
+ description core link C8-C1 CHG-4569
  ip address 10.1.8.1 255.255.255.252
  ip router isis CORE
```

---

## Change v2s5-00080

**Intent:**

CHG-4219: prefer routes from PEER1 on C6 (local-preference 200); no change to accepted prefixes; document the PEER1 neighbor on C6; allow 192.168.63.0/24 inbound from PEER1 on C6; all other filtering unchanged.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -36,7 +36,9 @@
 ip prefix-list PEER1-IN seq 20 permit 100.70.54.0/24
 ip prefix-list PEER1-IN seq 30 permit 100.99.235.0/24
+ip prefix-list PEER1-IN seq 40 permit 192.168.63.0/24
 !
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 200
 !
 router ospf 1
@@ -47,4 +49,5 @@
  bgp router-id 10.0.0.6
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
```

---

## Change v2s6-00082

**Intent:**

Change request 5873
- document the PEER2 neighbor on C1
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -45,4 +45,5 @@
  bgp router-id 10.0.0.1
  neighbor 192.0.2.6 remote-as 64902
+ neighbor 192.0.2.6 description PEER2 transit
  address-family ipv4
   neighbor 192.0.2.6 activate
```

---

Reply now with 20 JSON lines, one per change, ids in the order above.
