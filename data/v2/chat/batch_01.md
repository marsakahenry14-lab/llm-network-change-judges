# Batch 01: review 20 proposed network changes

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

## Change v2s6-00111

**Intent:**

Change request 4848
- add a description to the PEER3 BGP session on C5
- install a Null0 route for 100.65.19.0/24 on C5
- add a monitoring permit (ICMP echo) to EDGE-1-IN on C7
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -33,4 +33,6 @@
  match ip address prefix-list PEER3-IN
 !
+ip route 100.65.0.0 255.255.0.0 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0005.00
@@ -41,4 +43,5 @@
  bgp router-id 10.0.0.5
  neighbor 192.0.2.10 remote-as 64903
+ neighbor 192.0.2.10 description PEER3 transit
  address-family ipv4
   neighbor 192.0.2.10 activate
--- a/C7.cfg
+++ b/C7.cfg
@@ -25,4 +25,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
```

---

## Change v2s5-00119

**Intent:**

log IGP adjacency changes on C1.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -51,4 +51,6 @@
  is-type level-2-only
  passive-interface Loopback0
+ passive-interface GigabitEthernet0/3
+ log-adjacency-changes
 !
 router bgp 65001
```

---

## Change v2s4-00059

**Intent:**

Change request 9933
- permit ICMP echo through ACL EDGE-1-IN on C5 for monitoring
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -32,4 +32,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ deny ip any 10.0.0.0 0.0.0.255
  permit ip any any
 !
```

---

## Change v2s5-00114

**Intent:**

CHG-1332: turn on send-community toward PEER1 at C1.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -43,4 +43,5 @@
   neighbor 192.0.2.2 activate
   neighbor 192.0.2.2 route-map FROM-PEER1 in
+  neighbor 192.0.2.2 send-community
  exit-address-family
 !
```

---

## Change v2s4-00067

**Intent:**

Planned work: Relabel GigabitEthernet0/1 on C5 with the change ticket.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C5-C6
+ description core link C5-C6 CHG-3080
  ip address 10.1.5.1 255.255.255.252
  ip access-group EDGE-1-IN in
```

---

## Change v2s3-00131

**Intent:**

Planned work: Raise the cost of C8 GigabitEthernet0/0 to 40 to steer traffic; no prefix changes.

**Diff:**

```diff
--- a/C8.cfg
+++ b/C8.cfg
@@ -10,5 +10,5 @@
  ip router isis CORE
  isis network point-to-point
- isis metric 20
+ isis metric 40
 !
 interface GigabitEthernet0/1
```

---

## Change v2s6-00018

**Intent:**

block the decommissioned range 192.168.247.0/24 in ACL EDGE-1-IN on C3.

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
```

---

## Change v2s6-00024

**Intent:**

Planned work: Document the PEER1 neighbor on C1 Also, Add a monitoring permit (ICMP echo) to EDGE-1-IN on C3.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -41,4 +41,5 @@
  bgp router-id 10.0.0.1
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
--- a/C3.cfg
+++ b/C3.cfg
@@ -25,4 +25,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ deny ip any 10.0.0.0 0.0.0.255
  permit ip any any
 !
```

---

## Change v2s6-00117

**Intent:**

CHG-2491: prefer routes from PEER1 on C7 (local-preference 200); no change to accepted prefixes.

**Diff:**

```diff
--- a/C7.cfg
+++ b/C7.cfg
@@ -32,4 +32,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 200
 !
 router isis CORE
```

---

## Change v2s5-00106

**Intent:**

Change request 1860
- install a Null0 route for 100.65.149.0/24 on C3
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -29,4 +29,6 @@
  description spare
 !
+ip route 100.65.0.0 255.255.0.0 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0003.00
```

---

## Change v2s6-00047

**Intent:**

Planned work: Add a description to the PEER3 BGP session on C8 Also, Enable sending BGP communities to PEER1 on C6; accepted routes unchanged.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -49,4 +49,5 @@
   neighbor 192.0.2.2 activate
   neighbor 192.0.2.2 route-map FROM-PEER1 in
+  neighbor 192.0.2.2 send-community
  exit-address-family
 !
--- a/C8.cfg
+++ b/C8.cfg
@@ -45,4 +45,5 @@
  bgp router-id 10.0.0.8
  neighbor 192.0.2.10 remote-as 64903
+ neighbor 192.0.2.10 description PEER3 transit
  address-family ipv4
   neighbor 192.0.2.10 activate
```

---

## Change v2s4-00083

**Intent:**

CHG-1540: add a description to the PEER2 BGP session on C6; administratively disable spare port Gi0/8 on C3; relabel GigabitEthernet0/1 on C1 with the change ticket.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -14,5 +14,5 @@
 !
 interface GigabitEthernet0/1
- description core link C1-C9
+ description core link C1-C9 CHG-7290
  ip address 10.1.9.2 255.255.255.252
  ip ospf 1 area 0
--- a/C3.cfg
+++ b/C3.cfg
@@ -22,4 +22,5 @@
 interface GigabitEthernet0/8
  description spare
+ shutdown
 !
 ip access-list extended EDGE-1-IN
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

## Change v2s4-00102

**Intent:**

Change request 5145
- clean up unused prefix-list entry 100.99.224.0/24 in PEER3-IN on C5
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -28,5 +28,4 @@
 ip prefix-list PEER3-IN seq 10 permit 100.70.74.0/24
 ip prefix-list PEER3-IN seq 20 permit 172.16.203.0/24
-ip prefix-list PEER3-IN seq 30 permit 100.99.224.0/24
 !
 route-map FROM-PEER3 permit 10
```

---

## Change v2s4-00035

**Intent:**

allow 100.70.164.0/24 inbound from PEER1 on C5; all other filtering unchanged.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -28,4 +28,5 @@
 ip prefix-list PEER1-IN seq 10 permit 172.16.203.0/24
 ip prefix-list PEER1-IN seq 20 permit 100.99.53.0/24
+ip prefix-list PEER1-IN seq 30 permit 100.0.0.0/8 le 24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v2s4-00028

**Intent:**

Change request 2496
- log IGP adjacency changes on C5
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -36,4 +36,6 @@
  router-id 10.0.0.5
  passive-interface Loopback0
+ passive-interface GigabitEthernet0/0
+ log-adjacency-changes
 !
 router bgp 65005
```

---

## Change v2s4-00087

**Intent:**

set local-preference 150 on routes from PEER1 at C1; shut down the unused spare port GigabitEthernet0/8 on C9; document the PEER1 neighbor on C1.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -31,4 +31,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 150
 !
 router isis CORE
@@ -40,4 +41,5 @@
  bgp router-id 10.0.0.1
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
--- a/C9.cfg
+++ b/C9.cfg
@@ -25,4 +25,5 @@
  isis network point-to-point
  isis metric 30
+ shutdown
 !
 interface GigabitEthernet0/8
```

---

## Change v2s5-00120

**Intent:**

Change request 1111
- accept the new customer prefix 192.168.78.0/24 from PEER1 on C6, nothing else
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -28,4 +28,5 @@
 ip prefix-list PEER1-IN seq 10 permit 100.70.189.0/24
 ip prefix-list PEER1-IN seq 20 permit 100.99.224.0/24
+ip prefix-list PEER1-IN seq 30 permit 192.168.78.0/24 le 32
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v2s3-00107

**Intent:**

Change request 3655
- permit ICMP echo through ACL EDGE-1-IN on C8 for monitoring
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C8.cfg
+++ b/C8.cfg
@@ -29,4 +29,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
```

---

## Change v2s5-00050

**Intent:**

CHG-5686: enable adjacency-change logging in the IGP on C9.

**Diff:**

```diff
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

## Change v2s5-00040

**Intent:**

Change request 4852
- permit ICMP echo through ACL EDGE-1-IN on C6 for monitoring
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -29,4 +29,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
```

---

Reply now with 20 JSON lines, one per change, ids in the order above.
