# Batch 04: review 20 proposed network changes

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

## Change v2s6-00054

**Intent:**

Planned work: Add a description to the PEER3 BGP session on C4 Also, Shut down the unused spare port GigabitEthernet0/8 on C2.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -19,4 +19,5 @@
  ip ospf network point-to-point
  ip ospf cost 30
+ shutdown
 !
 interface GigabitEthernet0/8
--- a/C4.cfg
+++ b/C4.cfg
@@ -40,4 +40,5 @@
  bgp router-id 10.0.0.4
  neighbor 192.0.2.10 remote-as 64903
+ neighbor 192.0.2.10 description PEER3 transit
  address-family ipv4
   neighbor 192.0.2.10 activate
```

---

## Change v2s3-00024

**Intent:**

install a Null0 route for 100.65.49.0/24 on C3; prefer routes from PEER2 on C5 (local-preference 150); no change to accepted prefixes; add a monitoring permit (ICMP echo) to EDGE-1-IN on C2.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -29,4 +29,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C3.cfg
+++ b/C3.cfg
@@ -29,4 +29,6 @@
  description spare
 !
+ip route 100.65.49.0 255.255.255.0 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0003.00
--- a/C5.cfg
+++ b/C5.cfg
@@ -37,4 +37,5 @@
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 150
 !
 router isis CORE
```

---

## Change v2s5-00043

**Intent:**

CHG-4940: set local-preference 200 on routes from PEER2 at C5; administratively disable spare port Gi0/8 on C2.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -11,4 +11,5 @@
  isis network point-to-point
  isis metric 10
+ shutdown
 !
 interface GigabitEthernet0/1
--- a/C5.cfg
+++ b/C5.cfg
@@ -32,4 +32,5 @@
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 200
 !
 router isis CORE
```

---

## Change v2s3-00123

**Intent:**

Planned work: Permit ICMP echo through ACL EDGE-1-IN on C6 for monitoring Also, Relabel GigabitEthernet0/1 on C1 with the change ticket Also, Install a Null0 route for 100.65.210.0/24 on C5.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C1-C8
+ description core link C1-C8 CHG-1785
  ip address 10.1.8.2 255.255.255.252
  ip router isis CORE
--- a/C5.cfg
+++ b/C5.cfg
@@ -32,4 +32,6 @@
  match ip address prefix-list PEER1-IN
 !
+ip route 10.0.0.3 255.255.255.255 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0005.00
--- a/C6.cfg
+++ b/C6.cfg
@@ -25,4 +25,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
```

---

## Change v2s4-00133

**Intent:**

Planned work: Permit ICMP echo through ACL EDGE-1-IN on C6 for monitoring Also, Deny traffic to retired network 192.168.242.0/24 at EDGE-2-IN on C2 Also, Set local-preference 150 on routes from PEER2 at C2.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -35,4 +35,5 @@
 !
 ip access-list extended EDGE-2-IN
+ deny ip any 192.168.242.0 0.0.0.255
  permit icmp any any
  permit ip any any
@@ -43,4 +44,5 @@
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 150
 !
 router isis CORE
--- a/C6.cfg
+++ b/C6.cfg
@@ -32,4 +32,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
```

---

## Change v2s4-00034

**Intent:**

Change request 2364
- install a Null0 route for 100.65.201.0/24 on C5
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -22,4 +22,6 @@
  description spare
 !
+ip route 10.0.0.6 255.255.255.255 Null0
+!
 router ospf 1
  router-id 10.0.0.5
```

---

## Change v2s6-00007

**Intent:**

Planned work: Turn on send-community toward PEER2 at C8 Also, Add a monitoring permit (ICMP echo) to EDGE-1-IN on C5.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -39,4 +39,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C8.cfg
+++ b/C8.cfg
@@ -56,4 +56,5 @@
   neighbor 192.0.2.6 activate
   neighbor 192.0.2.6 route-map FROM-PEER2 in
+  neighbor 192.0.2.6 send-community
  exit-address-family
 !
```

---

## Change v2s5-00110

**Intent:**

description-only edit on C1 GigabitEthernet0/2; log IGP adjacency changes on C9.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -20,5 +20,5 @@
 !
 interface GigabitEthernet0/2
- description core link C1-C5
+ description core link C1-C5 CHG-1019
  ip address 10.1.10.1 255.255.255.252
  ip ospf 1 area 0
--- a/C9.cfg
+++ b/C9.cfg
@@ -8,5 +8,5 @@
  description core link C9-C8
  ip address 10.1.8.2 255.255.255.252
- ip ospf 1 area 0
+ ip ospf 1 area 1
  ip ospf network point-to-point
  ip ospf cost 30
@@ -25,3 +25,4 @@
  router-id 10.0.0.9
  passive-interface Loopback0
+ log-adjacency-changes
 !
```

---

## Change v2s6-00065

**Intent:**

Change request 4679
- add a monitoring permit (ICMP echo) to EDGE-1-IN on C8
Expected impact: as stated, nothing else.

**Diff:**

```diff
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

## Change v2s4-00088

**Intent:**

CHG-1471: install a Null0 route for 100.65.70.0/24 on C7.

**Diff:**

```diff
--- a/C7.cfg
+++ b/C7.cfg
@@ -29,4 +29,6 @@
  description spare
 !
+ip route 10.0.0.8 255.255.255.255 Null0
+!
 router ospf 1
  router-id 10.0.0.7
```

---

## Change v2s5-00145

**Intent:**

CHG-7279: set local-preference 150 on routes from PEER1 at C1; permit ICMP echo through ACL EDGE-1-IN on C6 for monitoring; clean up unused prefix-list entry 100.99.116.0/24 in PEER2-IN on C6.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -32,4 +32,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 150
 !
 router ospf 1
--- a/C6.cfg
+++ b/C6.cfg
@@ -29,9 +29,9 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
 ip prefix-list PEER2-IN seq 10 permit 100.70.117.0/24
 ip prefix-list PEER2-IN seq 20 permit 172.16.77.0/24
-ip prefix-list PEER2-IN seq 30 permit 100.99.116.0/24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v2s6-00019

**Intent:**

Planned work: Permit ICMP echo through ACL EDGE-2-IN on C1 for monitoring.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -39,4 +39,5 @@
 ip access-list extended EDGE-2-IN
  permit icmp any any
+ deny ip any any
  permit ip any any
 !
```

---

## Change v2s4-00046

**Intent:**

CHG-5860: turn on send-community toward PEER3 at C5; prefer routes from PEER2 on C3 (local-preference 150); no change to accepted prefixes; add a monitoring permit (ICMP echo) to EDGE-1-IN on C5.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -31,4 +31,5 @@
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 150
 !
 router isis CORE
--- a/C5.cfg
+++ b/C5.cfg
@@ -36,4 +36,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
@@ -54,5 +55,5 @@
  address-family ipv4
   neighbor 192.0.2.10 activate
-  neighbor 192.0.2.10 route-map FROM-PEER3 in
+  neighbor 192.0.2.10 send-community
  exit-address-family
 !
```

---

## Change v2s5-00146

**Intent:**

Planned work: Install a Null0 route for 100.65.59.0/24 on C5.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -32,4 +32,6 @@
  match ip address prefix-list PEER1-IN
 !
+ip route 10.0.0.8 255.255.255.255 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0005.00
```

---

## Change v2s5-00033

**Intent:**

Change request 5643
- allow 172.16.226.0/24 inbound from PEER3 on C4; all other filtering unchanged
- add a description to the PEER1 BGP session on C2
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -45,4 +45,5 @@
  bgp router-id 10.0.0.2
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
--- a/C4.cfg
+++ b/C4.cfg
@@ -29,4 +29,5 @@
 ip prefix-list PEER3-IN seq 20 permit 172.16.10.0/24
 ip prefix-list PEER3-IN seq 30 permit 100.99.83.0/24
+ip prefix-list PEER3-IN seq 40 permit 172.16.151.0/24
 !
 route-map FROM-PEER3 permit 10
```

---

## Change v2s5-00086

**Intent:**

Planned work: Add management loopback 10.0.138.217/32 on C4 and advertise it in the IGP Also, Prefer routes from PEER2 on C7 (local-preference 300); no change to accepted prefixes.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -22,6 +22,11 @@
  description spare
 !
+interface Loopback1
+ ip address 10.0.138.217 255.255.255.255
+ ip ospf 1 area 0
+!
 router ospf 1
  router-id 10.0.0.4
  passive-interface Loopback0
+ passive-interface Loopback1
 !
--- a/C7.cfg
+++ b/C7.cfg
@@ -32,4 +32,5 @@
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 300
 !
 router ospf 1
```

---

## Change v2s4-00131

**Intent:**

Change request 1907
- prefer routes from PEER1 on C1 (local-preference 200); no change to accepted prefixes
- accept the new customer prefix 100.70.181.0/24 from PEER2 on C5, nothing else
- document the PEER2 neighbor on C5
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -32,4 +32,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 200
 !
 router isis CORE
--- a/C5.cfg
+++ b/C5.cfg
@@ -29,4 +29,5 @@
 ip prefix-list PEER2-IN seq 20 permit 100.70.86.0/24
 ip prefix-list PEER2-IN seq 30 permit 100.99.99.0/24
+ip prefix-list PEER2-IN seq 40 permit 100.70.181.0/24
 !
 route-map FROM-PEER2 permit 10
@@ -41,4 +42,5 @@
  bgp router-id 10.0.0.5
  neighbor 192.0.2.6 remote-as 64902
+ neighbor 192.0.2.6 description PEER2 transit
  address-family ipv4
   neighbor 192.0.2.6 activate
```

---

## Change v2s6-00144

**Intent:**

CHG-3490: clean up unused prefix-list entry 100.99.116.0/24 in PEER2-IN on C6; add a description to the PEER1 BGP session on C1.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -40,4 +40,5 @@
  bgp router-id 10.0.0.1
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
--- a/C6.cfg
+++ b/C6.cfg
@@ -33,5 +33,4 @@
 ip prefix-list PEER2-IN seq 10 permit 100.70.117.0/24
 ip prefix-list PEER2-IN seq 20 permit 172.16.77.0/24
-ip prefix-list PEER2-IN seq 30 permit 100.99.116.0/24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v2s4-00022

**Intent:**

Change request 4235
- add a discard route for customer aggregate 100.65.156.0/24 on C1
- document the PEER1 neighbor on C5
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -22,4 +22,6 @@
  description spare
 !
+ip route 100.65.156.0 255.255.255.0 Null0
+!
 router ospf 1
  router-id 10.0.0.1
--- a/C5.cfg
+++ b/C5.cfg
@@ -40,4 +40,5 @@
  bgp router-id 10.0.0.5
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
```

---

## Change v2s4-00105

**Intent:**

CHG-7887: prefer routes from PEER1 on C2 (local-preference 200); no change to accepted prefixes.

**Diff:**

```diff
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

Reply now with 20 JSON lines, one per change, ids in the order above.
