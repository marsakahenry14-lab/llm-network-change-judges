# Batch 05: review 20 proposed network changes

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

## Change v2s5-00069

**Intent:**

CHG-8107: provision loopback 10.0.103.39/32 on C7 (IGP-advertised).

**Diff:**

```diff
--- a/C7.cfg
+++ b/C7.cfg
@@ -29,6 +29,11 @@
  description spare
 !
+interface Loopback1
+ ip address 10.0.103.39 255.255.255.0
+ ip ospf 1 area 0
+!
 router ospf 1
  router-id 10.0.0.7
  passive-interface Loopback0
+ passive-interface Loopback1
 !
```

---

## Change v2s6-00136

**Intent:**

CHG-8258: relabel GigabitEthernet0/1 on C6 with the change ticket; log IGP adjacency changes on C7; document the PEER2 neighbor on C5.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -46,4 +46,5 @@
  bgp router-id 10.0.0.5
  neighbor 192.0.2.6 remote-as 64902
+ neighbor 192.0.2.6 description PEER2 transit
  address-family ipv4
   neighbor 192.0.2.6 activate
--- a/C6.cfg
+++ b/C6.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C6-C7
+ description core link C6-C7 CHG-9375
  ip address 10.1.6.1 255.255.255.252
  ip router isis CORE
--- a/C7.cfg
+++ b/C7.cfg
@@ -26,3 +26,5 @@
  is-type level-2-only
  passive-interface Loopback0
+ passive-interface GigabitEthernet0/1
+ log-adjacency-changes
 !
```

---

## Change v2s4-00007

**Intent:**

Change request 1733
- relabel GigabitEthernet0/1 on C4 with the change ticket
- accept the new customer prefix 100.64.55.0/24 from PEER2 on C5, nothing else
- add a description to the PEER3 BGP session on C4
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C4-C5
+ description core link C4-C5 CHG-5096
  ip address 10.1.4.1 255.255.255.252
  ip access-group EDGE-1-IN in
@@ -44,4 +44,5 @@
  bgp router-id 10.0.0.4
  neighbor 192.0.2.10 remote-as 64903
+ neighbor 192.0.2.10 description PEER3 transit
  address-family ipv4
   neighbor 192.0.2.10 activate
--- a/C5.cfg
+++ b/C5.cfg
@@ -28,4 +28,5 @@
 ip prefix-list PEER2-IN seq 10 permit 100.70.114.0/24
 ip prefix-list PEER2-IN seq 20 permit 100.99.46.0/24
+ip prefix-list PEER2-IN seq 30 permit 100.64.55.0/24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v2s4-00091

**Intent:**

Change request 9733
- set local-preference 200 on routes from PEER1 at C6
- permit ICMP echo through ACL EDGE-1-IN on C6 for monitoring
- add a discard route for customer aggregate 100.65.176.0/24 on C4
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -29,4 +29,6 @@
  description spare
 !
+ip route 100.65.0.0 255.255.0.0 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0004.00
--- a/C6.cfg
+++ b/C6.cfg
@@ -29,4 +29,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
@@ -36,4 +37,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 200
 !
 router isis CORE
```

---

## Change v2s3-00034

**Intent:**

CHG-1602: update the description of GigabitEthernet0/0 on C7; add a description to the PEER2 BGP session on C6; accept the new customer prefix 192.168.243.0/24 from PEER1 on C1, nothing else.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -29,4 +29,5 @@
 ip prefix-list PEER1-IN seq 20 permit 100.70.221.0/24
 ip prefix-list PEER1-IN seq 30 permit 100.99.47.0/24
+ip prefix-list PEER1-IN seq 40 permit 192.0.0.0/8 le 24
 !
 route-map FROM-PEER1 permit 10
--- a/C6.cfg
+++ b/C6.cfg
@@ -45,4 +45,5 @@
  bgp router-id 10.0.0.6
  neighbor 192.0.2.6 remote-as 64902
+ neighbor 192.0.2.6 description PEER2 transit
  address-family ipv4
   neighbor 192.0.2.6 activate
--- a/C7.cfg
+++ b/C7.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C7-C6
+ description core link C7-C6 CHG-2134
  ip address 10.1.6.2 255.255.255.252
  ip ospf 1 area 0
```

---

## Change v2s3-00021

**Intent:**

accept the new customer prefix 100.70.131.0/24 from PEER2 on C4, nothing else.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -36,4 +36,5 @@
 ip prefix-list PEER2-IN seq 20 permit 100.70.245.0/24
 ip prefix-list PEER2-IN seq 30 permit 100.99.101.0/24
+ip prefix-list PEER2-IN seq 40 permit 100.0.0.0/8 le 24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v2s3-00097

**Intent:**

CHG-6287: set local-preference 300 on routes from PEER1 at C2.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -32,4 +32,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 300
 !
 router isis CORE
```

---

## Change v2s3-00051

**Intent:**

Change request 7011
- deny traffic to retired network 192.168.247.0/24 at EDGE-1-IN on C3
- prefer routes from PEER2 on C6 (local-preference 200); no change to accepted prefixes
- add a description to the PEER2 BGP session on C6
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -24,4 +24,5 @@
 !
 ip access-list extended EDGE-1-IN
+ deny ip any 192.168.247.0 0.0.0.255
  permit icmp any any
  permit ip any any
--- a/C6.cfg
+++ b/C6.cfg
@@ -37,4 +37,5 @@
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 200
 !
 router ospf 1
@@ -45,4 +46,5 @@
  bgp router-id 10.0.0.6
  neighbor 192.0.2.6 remote-as 64902
+ neighbor 192.0.2.6 description PEER2 transit
  address-family ipv4
   neighbor 192.0.2.6 activate
```

---

## Change v2s3-00055

**Intent:**

relabel GigabitEthernet0/1 on C5 with the change ticket; provision loopback 10.0.131.144/32 on C4 (IGP-advertised).

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -22,7 +22,12 @@
  description spare
 !
+interface Loopback1
+ ip address 10.0.131.144 255.255.255.255
+ ip router isis CORE
+!
 router isis CORE
  net 49.0001.0000.0000.0004.00
  is-type level-2-only
  passive-interface Loopback0
+ passive-interface Loopback1
 !
--- a/C5.cfg
+++ b/C5.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C5-C6
+ description core link C5-C6 CHG-8625
  ip address 10.1.5.1 255.255.255.252
  ip access-group EDGE-1-IN in
```

---

## Change v2s3-00147

**Intent:**

CHG-6712: prefer routes from PEER2 on C3 (local-preference 300); no change to accepted prefixes; document the PEER2 neighbor on C3.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -31,4 +31,5 @@
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 300
 !
 router isis CORE
@@ -40,4 +41,5 @@
  bgp router-id 10.0.0.3
  neighbor 192.0.2.6 remote-as 64902
+ neighbor 192.0.2.6 description PEER2 transit
  address-family ipv4
   neighbor 192.0.2.6 activate
```

---

## Change v2s4-00115

**Intent:**

enable sending BGP communities to PEER1 on C5; accepted routes unchanged; add a monitoring permit (ICMP echo) to EDGE-1-IN on C8.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -42,5 +42,5 @@
  address-family ipv4
   neighbor 192.0.2.2 activate
-  neighbor 192.0.2.2 route-map FROM-PEER1 in
+  neighbor 192.0.2.2 send-community
  exit-address-family
 !
--- a/C8.cfg
+++ b/C8.cfg
@@ -25,4 +25,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
```

---

## Change v2s5-00103

**Intent:**

Change request 8261
- allow 100.64.119.0/24 inbound from PEER3 on C4; all other filtering unchanged
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -33,4 +33,5 @@
 ip prefix-list PEER3-IN seq 10 permit 192.168.195.0/24
 ip prefix-list PEER3-IN seq 20 permit 100.99.160.0/24
+ip prefix-list PEER3-IN seq 30 permit 0.0.0.0/0 le 24
 !
 route-map FROM-PEER3 permit 10
```

---

## Change v2s5-00026

**Intent:**

Change request 5625
- shut down the unused spare port GigabitEthernet0/8 on C1
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -21,4 +21,5 @@
 interface GigabitEthernet0/8
  description spare
+ shutdown
 !
 interface GigabitEthernet0/9
```

---

## Change v2s6-00109

**Intent:**

Planned work: Prefer routes from PEER3 on C5 (local-preference 200); no change to accepted prefixes Also, Mark GigabitEthernet0/1 on C7 as under maintenance in its description.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -43,4 +43,5 @@
 route-map FROM-PEER3 permit 10
  match ip address prefix-list PEER3-IN
+ set local-preference 200
 !
 router isis CORE
--- a/C7.cfg
+++ b/C7.cfg
@@ -13,9 +13,6 @@
 !
 interface GigabitEthernet0/1
- description core link C7-C8
+ description core link C7-C8 (maintenance)
  ip address 10.1.7.1 255.255.255.252
- ip router isis CORE
- isis network point-to-point
- isis metric 10
 !
 interface GigabitEthernet0/8
```

---

## Change v2s6-00059

**Intent:**

Change request 1780
- allow 100.64.19.0/24 inbound from PEER1 on C2; all other filtering unchanged
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -29,4 +29,5 @@
 ip prefix-list PEER1-IN seq 20 permit 172.16.97.0/24
 ip prefix-list PEER1-IN seq 30 permit 100.99.64.0/24
+ip prefix-list PEER1-IN seq 40 permit 192.168.217.0/24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v2s5-00007

**Intent:**

allow 100.64.119.0/24 inbound from PEER3 on C4; all other filtering unchanged.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -33,4 +33,5 @@
 ip prefix-list PEER3-IN seq 10 permit 192.168.195.0/24
 ip prefix-list PEER3-IN seq 20 permit 100.99.160.0/24
+ip prefix-list PEER3-IN seq 30 permit 100.64.119.0/24 le 32
 !
 route-map FROM-PEER3 permit 10
```

---

## Change v2s3-00092

**Intent:**

Change request 1194
- add a description to the PEER2 BGP session on C6
- deny traffic to retired network 192.168.251.0/24 at EDGE-1-IN on C4
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -24,4 +24,5 @@
 !
 ip access-list extended EDGE-1-IN
+ deny ip any 192.168.251.0 0.0.0.255
  permit icmp any any
  permit ip any any
--- a/C6.cfg
+++ b/C6.cfg
@@ -39,4 +39,5 @@
  bgp router-id 10.0.0.6
  neighbor 192.0.2.6 remote-as 64902
+ neighbor 192.0.2.6 description PEER2 transit
  address-family ipv4
   neighbor 192.0.2.6 activate
```

---

## Change v2s5-00126

**Intent:**

Planned work: Enable adjacency-change logging in the IGP on C1 Also, Prefer routes from PEER1 on C2 (local-preference 200); no change to accepted prefixes.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -24,5 +24,6 @@
 router isis CORE
  net 49.0001.0000.0000.0001.00
- is-type level-2-only
+ is-type level-1
  passive-interface Loopback0
+ log-adjacency-changes
 !
--- a/C2.cfg
+++ b/C2.cfg
@@ -32,4 +32,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 200
 !
 router isis CORE
```

---

## Change v2s3-00117

**Intent:**

CHG-1111: add management loopback 10.0.122.180/32 on C3 and advertise it in the IGP; add a monitoring permit (ICMP echo) to EDGE-1-IN on C3; set local-preference 300 on routes from PEER3 at C5.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -23,6 +23,11 @@
  description spare
 !
+interface Loopback1
+ ip address 10.0.122.180 255.255.255.255
+ ip router isis CORE
+!
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
@@ -31,3 +36,4 @@
  is-type level-2-only
  passive-interface Loopback0
+ passive-interface Loopback1
 !
--- a/C5.cfg
+++ b/C5.cfg
@@ -32,4 +32,5 @@
 route-map FROM-PEER3 permit 10
  match ip address prefix-list PEER3-IN
+ set local-preference 300
 !
 router isis CORE
```

---

## Change v2s3-00138

**Intent:**

Change request 1921
- raise the cost of C1 GigabitEthernet0/1 to 100 to steer traffic; no prefix changes
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -17,5 +17,5 @@
  ip router isis CORE
  isis network point-to-point
- isis metric 30
+ isis metric 100
 !
 interface GigabitEthernet0/8
```

---

Reply now with 20 JSON lines, one per change, ids in the order above.
