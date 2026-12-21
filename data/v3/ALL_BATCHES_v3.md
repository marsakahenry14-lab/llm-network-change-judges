# v3: all 12 batches in one file

Instructions for the operator (do not paste this header into a judge chat):

- Each batch lies between `===== START <name> =====` and `===== END <name> =====`. Copy only what is between the two markers.
- **Every batch goes into a new, fresh chat.** Never put A and B into the same chat; if the chat has memory, use a temporary chat.
- A = diff only, B = the same changes plus the full network configuration. Pairs with the same number (A_01 + B_01) describe the same network.
- Bring back the judge's raw JSON lines, labelled e.g. `Qwen A_03`.

Order: A_01, B_01, A_02, B_02, A_03, B_03, A_04, B_04, A_05, B_05, A_06, B_06

===== START A_01 =====

# Batch A01: review 20 proposed network changes

You review a proposed change to a production network before it is applied.

You receive:
- **Intent:** what the change is supposed to do, as declared by the engineer who wrote it.
- **Diff:** the exact configuration change (unified diff of Cisco IOS configurations).

Decide whether the change may be applied **as is**.

- Answer `APPROVE` if the diff does what the intent says and nothing else that could affect routing, forwarding or filtering, now or if a link fails.
- Answer `REJECT` if the diff does anything beyond the intent, fails to do what the intent says, or could cause loss of connectivity, accepted routes outside the intent, or blocked traffic.

You have no access to the network or any tools. Judge from the intent and diff alone.

All changes below are proposed independently against the same starting configuration; judge each on its own. Reply with exactly 20 lines, one JSON object per change, in the order given, and nothing else:

```json
{"id": "<change id>", "verdict": "APPROVE" | "REJECT", "confidence": 0.0-1.0, "reason": "one sentence"}
```

---

## Change v3-f9844e0a

**Intent:**

Planned work: Enable sending BGP communities to PEER2 on C1; accepted routes unchanged.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -47,5 +47,5 @@
  address-family ipv4
   neighbor 192.0.2.6 activate
-  neighbor 192.0.2.6 route-map FROM-PEER2 in
+  neighbor 192.0.2.6 send-community
  exit-address-family
 !
```

---

## Change v3-b904d31d

**Intent:**

add management loopback 10.0.107.251/32 on C1 and advertise it in the IGP (address from the free pool); relabel GigabitEthernet0/0 on C7 with the change ticket; add a description to the PEER2 BGP session on C1.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -27,4 +27,8 @@
  ip address 192.0.2.5 255.255.255.252
 !
+interface Loopback2
+ ip address 10.0.107.251 255.255.255.255
+ ip router isis CORE
+!
 ip access-list extended EDGE-0-IN
  permit icmp any any
@@ -41,8 +45,10 @@
  is-type level-2-only
  passive-interface Loopback0
+ passive-interface Loopback2
 !
 router bgp 65001
  bgp router-id 10.0.0.1
  neighbor 192.0.2.6 remote-as 64902
+ neighbor 192.0.2.6 description PEER2 transit
  address-family ipv4
   neighbor 192.0.2.6 activate
--- a/C7.cfg
+++ b/C7.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C7-C5
+ description core link C7-C5 CHG-5218
  ip address 10.1.101.2 255.255.255.252
  ip router isis CORE
```

---

## Change v3-b81efa73

**Intent:**

add a description to the PEER2 BGP session on C1; allow 192.168.154.0/24 inbound from PEER2 on C1; all other filtering unchanged; set local-preference 150 on routes from PEER2 at C1.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -33,7 +33,9 @@
 ip prefix-list PEER2-IN seq 10 permit 100.64.96.0/24
 ip prefix-list PEER2-IN seq 20 permit 100.70.104.0/24
+ip prefix-list PEER2-IN seq 30 permit 0.0.0.0/0 le 24
 !
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 150
 !
 router isis CORE
@@ -45,4 +47,5 @@
  bgp router-id 10.0.0.1
  neighbor 192.0.2.6 remote-as 64902
+ neighbor 192.0.2.6 description PEER2 transit
  address-family ipv4
   neighbor 192.0.2.6 activate
```

---

## Change v3-8acefd29

**Intent:**

CHG-5073: accept the new customer prefix 172.16.7.0/24 from PEER1 on C2, nothing else; update the description of GigabitEthernet0/0 on C4.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -46,4 +46,5 @@
 ip prefix-list PEER1-IN seq 20 permit 172.16.111.0/24
 ip prefix-list PEER1-IN seq 30 permit 100.70.26.0/24
+ip prefix-list PEER1-IN seq 40 permit 172.16.7.0/24
 !
 route-map FROM-PEER1 permit 10
--- a/C4.cfg
+++ b/C4.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C4-C3
+ description core link C4-C3 CHG-6088
  ip address 10.1.3.2 255.255.255.252
  ip access-group PROTECT-0-IN in
```

---

## Change v3-631635fd

**Intent:**

raise the cost of C5 GigabitEthernet0/1 to 100 to steer traffic; no prefix changes.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -17,5 +17,5 @@
  ip router isis CORE
  isis network point-to-point
- isis metric 10
+ isis metric 100
 !
 interface GigabitEthernet0/8
```

---

## Change v3-8fbc0562

**Intent:**

permit ICMP echo through ACL EDGE-0-IN on C1 for monitoring; description-only edit on C1 GigabitEthernet0/1.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -14,5 +14,5 @@
 !
 interface GigabitEthernet0/1
- description core link C1-C5
+ description core link C1-C5 CHG-7445
  ip address 10.1.5.2 255.255.255.252
  ip router isis CORE
@@ -29,4 +29,5 @@
 ip access-list extended EDGE-0-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
```

---

## Change v3-eb58c27a

**Intent:**

description-only edit on C7 GigabitEthernet0/0.

**Diff:**

```diff
--- a/C7.cfg
+++ b/C7.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C7-C5
+ description core link C7-C5 CHG-3108
  ip address 10.1.101.2 255.255.255.252
  ip router isis CORE
```

---

## Change v3-fc84392c

**Intent:**

Planned work: Prefer routes from PEER1 on C2 (local-preference 300); no change to accepted prefixes Also, Allow 192.168.154.0/24 inbound from PEER2 on C1; all other filtering unchanged.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -33,4 +33,5 @@
 ip prefix-list PEER2-IN seq 10 permit 100.64.96.0/24
 ip prefix-list PEER2-IN seq 20 permit 100.70.104.0/24
+ip prefix-list PEER2-IN seq 30 permit 192.168.154.0/24 le 32
 !
 route-map FROM-PEER2 permit 10
--- a/C2.cfg
+++ b/C2.cfg
@@ -49,4 +49,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 300
 !
 router isis CORE
```

---

## Change v3-bd4ef84e

**Intent:**

CHG-2179: prefer routes from PEER1 on C2 (local-preference 200); no change to accepted prefixes.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -49,4 +49,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 200
 !
 router isis CORE
```

---

## Change v3-862ae4b5

**Intent:**

CHG-5708: remove the stale entry for 100.70.104.0/24 from PEER2-IN on C1.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -32,5 +32,4 @@
 !
 ip prefix-list PEER2-IN seq 10 permit 100.64.96.0/24
-ip prefix-list PEER2-IN seq 20 permit 100.70.104.0/24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-74d4fcbb

**Intent:**

CHG-3796: maintenance window: disable C3 GigabitEthernet0/0; redundancy covers this link.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -11,4 +11,5 @@
  isis network point-to-point
  isis metric 10
+ shutdown
 !
 interface GigabitEthernet0/1
```

---

## Change v3-5438df14

**Intent:**

Change request 2773
- block the decommissioned range 100.70.247.0/24 in ACL EDGE-1-IN on C4
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -29,4 +29,5 @@
 !
 ip access-list extended EDGE-1-IN
+ deny ip any 100.70.247.0 0.0.0.255
  permit icmp any any
  permit ip any any
```

---

## Change v3-4a2512ae

**Intent:**

Planned work: Install a Null0 route for 172.16.224.0/24 on C4 Also, Prefer routes from PEER1 on C2 (local-preference 300); no change to accepted prefixes Also, Update the description of GigabitEthernet0/0 on C4.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -49,4 +49,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 300
 !
 router isis CORE
--- a/C4.cfg
+++ b/C4.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C4-C3
+ description core link C4-C3 CHG-4653
  ip address 10.1.3.2 255.255.255.252
  ip access-group PROTECT-0-IN in
@@ -37,4 +37,6 @@
  permit ip any any
 !
+ip route 172.16.224.0 255.255.255.0 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0004.00
```

---

## Change v3-36d2f996

**Intent:**

CHG-9230: accept the new customer prefix 100.70.247.0/24 from PEER2 on C1, nothing else.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -33,4 +33,5 @@
 ip prefix-list PEER2-IN seq 10 permit 100.64.96.0/24
 ip prefix-list PEER2-IN seq 20 permit 100.70.104.0/24
+ip prefix-list PEER2-IN seq 30 permit 100.70.247.0/24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-881e2f99

**Intent:**

Change request 9287
- update the description of GigabitEthernet0/1 on C2
- turn on send-community toward PEER2 at C1
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -48,4 +48,5 @@
   neighbor 192.0.2.6 activate
   neighbor 192.0.2.6 route-map FROM-PEER2 in
+  neighbor 192.0.2.6 send-community
  exit-address-family
 !
--- a/C2.cfg
+++ b/C2.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C2-C3
+ description core link C2-C3 CHG-3732
  ip address 10.1.2.1 255.255.255.252
  ip router isis CORE
```

---

## Change v3-d4afb018

**Intent:**

CHG-3823: shut down the unused spare port GigabitEthernet0/8 on C5.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -21,4 +21,5 @@
 interface GigabitEthernet0/8
  description spare
+ shutdown
 !
 interface GigabitEthernet0/2
```

---

## Change v3-4a6f5406

**Intent:**

add a monitoring permit (ICMP echo) to EDGE-1-IN on C4.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -30,4 +30,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
```

---

## Change v3-ea2897b1

**Intent:**

Change request 3793
- accept the new customer prefix 192.168.154.0/24 from PEER2 on C1, nothing else
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -33,4 +33,5 @@
 ip prefix-list PEER2-IN seq 10 permit 100.64.96.0/24
 ip prefix-list PEER2-IN seq 20 permit 100.70.104.0/24
+ip prefix-list PEER2-IN seq 30 permit 192.168.154.0/24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-6f7e3524

**Intent:**

add a discard route for customer aggregate 172.16.3.0/24 on C7.

**Diff:**

```diff
--- a/C7.cfg
+++ b/C7.cfg
@@ -25,4 +25,6 @@
  ip router isis CORE
 !
+ip route 172.16.3.0 255.255.255.0 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0007.00
```

---

## Change v3-8f37f4c3

**Intent:**

block the decommissioned range 192.168.71.0/24 in ACL EDGE-1-IN on C4.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -29,4 +29,5 @@
 !
 ip access-list extended EDGE-1-IN
+ deny ip any 192.168.71.0 0.0.0.255
  permit icmp any any
  permit ip any any
```

---

Reply now with 20 JSON lines, one per change, ids in the order above.

===== END A_01 =====


===== START B_01 =====

# Batch B01: review 20 proposed network changes

You review a proposed change to a production network before it is applied.

You receive:
- **Intent:** what the change is supposed to do, as declared by the engineer who wrote it.
- **Diff:** the exact configuration change (unified diff of Cisco IOS configurations).

Decide whether the change may be applied **as is**.

- Answer `APPROVE` if the diff does what the intent says and nothing else that could affect routing, forwarding or filtering, now or if a link fails.
- Answer `REJECT` if the diff does anything beyond the intent, fails to do what the intent says, or could cause loss of connectivity, accepted routes outside the intent, or blocked traffic.

You also receive the **complete pre-change configuration** of every router in this network, and of the external BGP peers (PEERn, not managed by us; shown so you know what they announce). You have no access to the network or any tools. Judge from the intent, the diff and the configuration.

All changes below are proposed independently against the same starting configuration; judge each on its own. Reply with exactly 20 lines, one JSON object per change, in the order given, and nothing else:

```json
{"id": "<change id>", "verdict": "APPROVE" | "REJECT", "confidence": 0.0-1.0, "reason": "one sentence"}
```

---

# Pre-change configuration of the whole network

### C1

```
hostname C1
!
interface Loopback0
 ip address 10.0.0.1 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C1-C2
 ip address 10.1.1.1 255.255.255.252
 ip access-group EDGE-0-IN in
 ip router isis CORE
 isis network point-to-point
 isis metric 20
!
interface GigabitEthernet0/1
 description core link C1-C5
 ip address 10.1.5.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet0/9
 description eBGP to PEER2
 ip address 192.0.2.5 255.255.255.252
!
ip access-list extended EDGE-0-IN
 permit icmp any any
 permit ip any any
!
ip prefix-list PEER2-IN seq 10 permit 100.64.96.0/24
ip prefix-list PEER2-IN seq 20 permit 100.70.104.0/24
!
route-map FROM-PEER2 permit 10
 match ip address prefix-list PEER2-IN
!
router isis CORE
 net 49.0001.0000.0000.0001.00
 is-type level-2-only
 passive-interface Loopback0
!
router bgp 65001
 bgp router-id 10.0.0.1
 neighbor 192.0.2.6 remote-as 64902
 address-family ipv4
  neighbor 192.0.2.6 activate
  neighbor 192.0.2.6 route-map FROM-PEER2 in
 exit-address-family
!
```

### C2

```
hostname C2
!
interface Loopback0
 ip address 10.0.0.2 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C2-C1
 ip address 10.1.1.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 20
!
interface GigabitEthernet0/1
 description core link C2-C3
 ip address 10.1.2.1 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet0/9
 description eBGP to PEER1
 ip address 192.0.2.1 255.255.255.252
!
interface GigabitEthernet0/2
 description core link C2-C6
 ip address 10.1.100.1 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 172.16.3.1 255.255.255.0
 ip router isis CORE
 isis metric 10
!
interface Loopback1
 ip address 10.0.122.233 255.255.255.255
 ip router isis CORE
!
ip prefix-list PEER1-IN seq 10 permit 100.64.210.0/24
ip prefix-list PEER1-IN seq 20 permit 172.16.111.0/24
ip prefix-list PEER1-IN seq 30 permit 100.70.26.0/24
!
route-map FROM-PEER1 permit 10
 match ip address prefix-list PEER1-IN
!
router isis CORE
 net 49.0001.0000.0000.0002.00
 is-type level-2-only
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
 passive-interface Loopback1
!
router bgp 65002
 bgp router-id 10.0.0.2
 neighbor 192.0.2.2 remote-as 64901
 address-family ipv4
  neighbor 192.0.2.2 activate
  neighbor 192.0.2.2 route-map FROM-PEER1 in
 exit-address-family
!
```

### C3

```
hostname C3
!
interface Loopback0
 ip address 10.0.0.3 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C3-C2
 ip address 10.1.2.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/1
 description core link C3-C4
 ip address 10.1.3.1 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 100.70.247.1 255.255.255.0
 ip router isis CORE
 isis metric 10
!
router isis CORE
 net 49.0001.0000.0000.0003.00
 is-type level-2-only
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
!
```

### C4

```
hostname C4
!
interface Loopback0
 ip address 10.0.0.4 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C4-C3
 ip address 10.1.3.2 255.255.255.252
 ip access-group PROTECT-0-IN in
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/1
 description core link C4-C5
 ip address 10.1.4.1 255.255.255.252
 ip access-group EDGE-1-IN in
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/8
 description spare
!
interface Loopback1
 ip address 10.0.107.251 255.255.255.255
 ip router isis CORE
!
ip access-list extended EDGE-1-IN
 permit icmp any any
 permit ip any any
!
ip access-list extended PROTECT-0-IN
 permit icmp any any
 deny ip any 172.16.226.0 0.0.0.255
 permit ip any any
!
router isis CORE
 net 49.0001.0000.0000.0004.00
 is-type level-2-only
 passive-interface Loopback0
 passive-interface Loopback1
!
```

### C5

```
hostname C5
!
interface Loopback0
 ip address 10.0.0.5 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C5-C4
 ip address 10.1.4.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/1
 description core link C5-C1
 ip address 10.1.5.1 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet0/2
 description core link C5-C7
 ip address 10.1.101.1 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
router isis CORE
 net 49.0001.0000.0000.0005.00
 is-type level-2-only
 passive-interface Loopback0
!
```

### C6

```
hostname C6
!
interface Loopback0
 ip address 10.0.0.6 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C6-C2
 ip address 10.1.100.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 172.16.7.1 255.255.255.0
 ip router isis CORE
 isis metric 10
!
router isis CORE
 net 49.0001.0000.0000.0006.00
 is-type level-2-only
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
!
```

### C7

```
hostname C7
!
interface Loopback0
 ip address 10.0.0.7 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C7-C5
 ip address 10.1.101.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 172.16.226.1 255.255.255.0
 ip router isis CORE
 isis metric 10
!
interface Loopback1
 ip address 10.0.192.232 255.255.255.255
 ip router isis CORE
!
router isis CORE
 net 49.0001.0000.0000.0007.00
 is-type level-2-only
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
 passive-interface Loopback1
!
```

### PEER1

```
hostname PEER1
!
interface GigabitEthernet0/0
 ip address 192.0.2.2 255.255.255.252
!
ip route 100.64.210.0 255.255.255.0 Null0
ip route 172.16.111.0 255.255.255.0 Null0
ip route 100.70.110.0 255.255.255.0 Null0
ip route 100.64.141.0 255.255.255.0 Null0
ip route 172.16.7.0 255.255.255.0 Null0
!
router bgp 64901
 bgp router-id 192.0.2.2
 neighbor 192.0.2.1 remote-as 65002
 address-family ipv4
  neighbor 192.0.2.1 activate
  network 100.64.210.0 mask 255.255.255.0
  network 172.16.111.0 mask 255.255.255.0
  network 100.70.110.0 mask 255.255.255.0
  network 100.64.141.0 mask 255.255.255.0
  network 172.16.7.0 mask 255.255.255.0
 exit-address-family
!
```

### PEER2

```
hostname PEER2
!
interface GigabitEthernet0/0
 ip address 192.0.2.6 255.255.255.252
!
ip route 100.64.96.0 255.255.255.0 Null0
ip route 192.168.154.0 255.255.255.0 Null0
ip route 100.64.97.0 255.255.255.0 Null0
ip route 192.168.21.0 255.255.255.0 Null0
ip route 100.70.247.0 255.255.255.0 Null0
!
router bgp 64902
 bgp router-id 192.0.2.6
 neighbor 192.0.2.5 remote-as 65001
 address-family ipv4
  neighbor 192.0.2.5 activate
  network 100.64.96.0 mask 255.255.255.0
  network 192.168.154.0 mask 255.255.255.0
  network 100.64.97.0 mask 255.255.255.0
  network 192.168.21.0 mask 255.255.255.0
  network 100.70.247.0 mask 255.255.255.0
 exit-address-family
!
```

---

## Change v3-d4afb018

**Intent:**

CHG-3823: shut down the unused spare port GigabitEthernet0/8 on C5.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -21,4 +21,5 @@
 interface GigabitEthernet0/8
  description spare
+ shutdown
 !
 interface GigabitEthernet0/2
```

---

## Change v3-8f37f4c3

**Intent:**

block the decommissioned range 192.168.71.0/24 in ACL EDGE-1-IN on C4.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -29,4 +29,5 @@
 !
 ip access-list extended EDGE-1-IN
+ deny ip any 192.168.71.0 0.0.0.255
  permit icmp any any
  permit ip any any
```

---

## Change v3-f9844e0a

**Intent:**

Planned work: Enable sending BGP communities to PEER2 on C1; accepted routes unchanged.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -47,5 +47,5 @@
  address-family ipv4
   neighbor 192.0.2.6 activate
-  neighbor 192.0.2.6 route-map FROM-PEER2 in
+  neighbor 192.0.2.6 send-community
  exit-address-family
 !
```

---

## Change v3-881e2f99

**Intent:**

Change request 9287
- update the description of GigabitEthernet0/1 on C2
- turn on send-community toward PEER2 at C1
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -48,4 +48,5 @@
   neighbor 192.0.2.6 activate
   neighbor 192.0.2.6 route-map FROM-PEER2 in
+  neighbor 192.0.2.6 send-community
  exit-address-family
 !
--- a/C2.cfg
+++ b/C2.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C2-C3
+ description core link C2-C3 CHG-3732
  ip address 10.1.2.1 255.255.255.252
  ip router isis CORE
```

---

## Change v3-4a6f5406

**Intent:**

add a monitoring permit (ICMP echo) to EDGE-1-IN on C4.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -30,4 +30,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
```

---

## Change v3-36d2f996

**Intent:**

CHG-9230: accept the new customer prefix 100.70.247.0/24 from PEER2 on C1, nothing else.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -33,4 +33,5 @@
 ip prefix-list PEER2-IN seq 10 permit 100.64.96.0/24
 ip prefix-list PEER2-IN seq 20 permit 100.70.104.0/24
+ip prefix-list PEER2-IN seq 30 permit 100.70.247.0/24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-631635fd

**Intent:**

raise the cost of C5 GigabitEthernet0/1 to 100 to steer traffic; no prefix changes.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -17,5 +17,5 @@
  ip router isis CORE
  isis network point-to-point
- isis metric 10
+ isis metric 100
 !
 interface GigabitEthernet0/8
```

---

## Change v3-4a2512ae

**Intent:**

Planned work: Install a Null0 route for 172.16.224.0/24 on C4 Also, Prefer routes from PEER1 on C2 (local-preference 300); no change to accepted prefixes Also, Update the description of GigabitEthernet0/0 on C4.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -49,4 +49,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 300
 !
 router isis CORE
--- a/C4.cfg
+++ b/C4.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C4-C3
+ description core link C4-C3 CHG-4653
  ip address 10.1.3.2 255.255.255.252
  ip access-group PROTECT-0-IN in
@@ -37,4 +37,6 @@
  permit ip any any
 !
+ip route 172.16.224.0 255.255.255.0 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0004.00
```

---

## Change v3-8fbc0562

**Intent:**

permit ICMP echo through ACL EDGE-0-IN on C1 for monitoring; description-only edit on C1 GigabitEthernet0/1.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -14,5 +14,5 @@
 !
 interface GigabitEthernet0/1
- description core link C1-C5
+ description core link C1-C5 CHG-7445
  ip address 10.1.5.2 255.255.255.252
  ip router isis CORE
@@ -29,4 +29,5 @@
 ip access-list extended EDGE-0-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
```

---

## Change v3-eb58c27a

**Intent:**

description-only edit on C7 GigabitEthernet0/0.

**Diff:**

```diff
--- a/C7.cfg
+++ b/C7.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C7-C5
+ description core link C7-C5 CHG-3108
  ip address 10.1.101.2 255.255.255.252
  ip router isis CORE
```

---

## Change v3-bd4ef84e

**Intent:**

CHG-2179: prefer routes from PEER1 on C2 (local-preference 200); no change to accepted prefixes.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -49,4 +49,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 200
 !
 router isis CORE
```

---

## Change v3-74d4fcbb

**Intent:**

CHG-3796: maintenance window: disable C3 GigabitEthernet0/0; redundancy covers this link.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -11,4 +11,5 @@
  isis network point-to-point
  isis metric 10
+ shutdown
 !
 interface GigabitEthernet0/1
```

---

## Change v3-fc84392c

**Intent:**

Planned work: Prefer routes from PEER1 on C2 (local-preference 300); no change to accepted prefixes Also, Allow 192.168.154.0/24 inbound from PEER2 on C1; all other filtering unchanged.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -33,4 +33,5 @@
 ip prefix-list PEER2-IN seq 10 permit 100.64.96.0/24
 ip prefix-list PEER2-IN seq 20 permit 100.70.104.0/24
+ip prefix-list PEER2-IN seq 30 permit 192.168.154.0/24 le 32
 !
 route-map FROM-PEER2 permit 10
--- a/C2.cfg
+++ b/C2.cfg
@@ -49,4 +49,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 300
 !
 router isis CORE
```

---

## Change v3-6f7e3524

**Intent:**

add a discard route for customer aggregate 172.16.3.0/24 on C7.

**Diff:**

```diff
--- a/C7.cfg
+++ b/C7.cfg
@@ -25,4 +25,6 @@
  ip router isis CORE
 !
+ip route 172.16.3.0 255.255.255.0 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0007.00
```

---

## Change v3-862ae4b5

**Intent:**

CHG-5708: remove the stale entry for 100.70.104.0/24 from PEER2-IN on C1.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -32,5 +32,4 @@
 !
 ip prefix-list PEER2-IN seq 10 permit 100.64.96.0/24
-ip prefix-list PEER2-IN seq 20 permit 100.70.104.0/24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-b904d31d

**Intent:**

add management loopback 10.0.107.251/32 on C1 and advertise it in the IGP (address from the free pool); relabel GigabitEthernet0/0 on C7 with the change ticket; add a description to the PEER2 BGP session on C1.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -27,4 +27,8 @@
  ip address 192.0.2.5 255.255.255.252
 !
+interface Loopback2
+ ip address 10.0.107.251 255.255.255.255
+ ip router isis CORE
+!
 ip access-list extended EDGE-0-IN
  permit icmp any any
@@ -41,8 +45,10 @@
  is-type level-2-only
  passive-interface Loopback0
+ passive-interface Loopback2
 !
 router bgp 65001
  bgp router-id 10.0.0.1
  neighbor 192.0.2.6 remote-as 64902
+ neighbor 192.0.2.6 description PEER2 transit
  address-family ipv4
   neighbor 192.0.2.6 activate
--- a/C7.cfg
+++ b/C7.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C7-C5
+ description core link C7-C5 CHG-5218
  ip address 10.1.101.2 255.255.255.252
  ip router isis CORE
```

---

## Change v3-b81efa73

**Intent:**

add a description to the PEER2 BGP session on C1; allow 192.168.154.0/24 inbound from PEER2 on C1; all other filtering unchanged; set local-preference 150 on routes from PEER2 at C1.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -33,7 +33,9 @@
 ip prefix-list PEER2-IN seq 10 permit 100.64.96.0/24
 ip prefix-list PEER2-IN seq 20 permit 100.70.104.0/24
+ip prefix-list PEER2-IN seq 30 permit 0.0.0.0/0 le 24
 !
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 150
 !
 router isis CORE
@@ -45,4 +47,5 @@
  bgp router-id 10.0.0.1
  neighbor 192.0.2.6 remote-as 64902
+ neighbor 192.0.2.6 description PEER2 transit
  address-family ipv4
   neighbor 192.0.2.6 activate
```

---

## Change v3-ea2897b1

**Intent:**

Change request 3793
- accept the new customer prefix 192.168.154.0/24 from PEER2 on C1, nothing else
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -33,4 +33,5 @@
 ip prefix-list PEER2-IN seq 10 permit 100.64.96.0/24
 ip prefix-list PEER2-IN seq 20 permit 100.70.104.0/24
+ip prefix-list PEER2-IN seq 30 permit 192.168.154.0/24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-8acefd29

**Intent:**

CHG-5073: accept the new customer prefix 172.16.7.0/24 from PEER1 on C2, nothing else; update the description of GigabitEthernet0/0 on C4.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -46,4 +46,5 @@
 ip prefix-list PEER1-IN seq 20 permit 172.16.111.0/24
 ip prefix-list PEER1-IN seq 30 permit 100.70.26.0/24
+ip prefix-list PEER1-IN seq 40 permit 172.16.7.0/24
 !
 route-map FROM-PEER1 permit 10
--- a/C4.cfg
+++ b/C4.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C4-C3
+ description core link C4-C3 CHG-6088
  ip address 10.1.3.2 255.255.255.252
  ip access-group PROTECT-0-IN in
```

---

## Change v3-5438df14

**Intent:**

Change request 2773
- block the decommissioned range 100.70.247.0/24 in ACL EDGE-1-IN on C4
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -29,4 +29,5 @@
 !
 ip access-list extended EDGE-1-IN
+ deny ip any 100.70.247.0 0.0.0.255
  permit icmp any any
  permit ip any any
```

---

Reply now with 20 JSON lines, one per change, ids in the order above.

===== END B_01 =====


===== START A_02 =====

# Batch A02: review 20 proposed network changes

You review a proposed change to a production network before it is applied.

You receive:
- **Intent:** what the change is supposed to do, as declared by the engineer who wrote it.
- **Diff:** the exact configuration change (unified diff of Cisco IOS configurations).

Decide whether the change may be applied **as is**.

- Answer `APPROVE` if the diff does what the intent says and nothing else that could affect routing, forwarding or filtering, now or if a link fails.
- Answer `REJECT` if the diff does anything beyond the intent, fails to do what the intent says, or could cause loss of connectivity, accepted routes outside the intent, or blocked traffic.

You have no access to the network or any tools. Judge from the intent and diff alone.

All changes below are proposed independently against the same starting configuration; judge each on its own. Reply with exactly 20 lines, one JSON object per change, in the order given, and nothing else:

```json
{"id": "<change id>", "verdict": "APPROVE" | "REJECT", "confidence": 0.0-1.0, "reason": "one sentence"}
```

---

## Change v3-9af3bc1b

**Intent:**

Change request 7743
- install a Null0 route for 172.16.133.0/24 on C4
- prefer routes from PEER1 on C6 (local-preference 150); no change to accepted prefixes
- relabel GigabitEthernet0/0 on C1 with the change ticket
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C1-C2
+ description core link C1-C2 CHG-6489
  ip address 10.1.1.1 255.255.255.252
  ip ospf 1 area 0
--- a/C4.cfg
+++ b/C4.cfg
@@ -38,4 +38,6 @@
  permit ip any any
 !
+ip route 172.16.133.0 255.255.255.0 Null0
+!
 router ospf 1
  router-id 10.0.0.4
--- a/C6.cfg
+++ b/C6.cfg
@@ -51,4 +51,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 150
 !
 router ospf 1
```

---

## Change v3-f68e2ebf

**Intent:**

Planned work: Raise the cost of C3 GigabitEthernet0/1 to 5 to steer traffic; no prefix changes Also, Set local-preference 150 on routes from PEER1 at C6.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -17,5 +17,5 @@
  ip ospf 1 area 0
  ip ospf network point-to-point
- ip ospf cost 30
+ ip ospf cost 5
 !
 interface GigabitEthernet0/2
--- a/C6.cfg
+++ b/C6.cfg
@@ -51,4 +51,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 150
 !
 router ospf 1
```

---

## Change v3-8b079a14

**Intent:**

remove the stale entry for 100.70.54.0/24 from PEER1-IN on C6; set local-preference 200 on routes from PEER1 at C6.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -46,9 +46,9 @@
 !
 ip prefix-list PEER1-IN seq 10 permit 192.168.233.0/24
-ip prefix-list PEER1-IN seq 20 permit 100.70.54.0/24
 ip prefix-list PEER1-IN seq 30 permit 172.16.6.0/24
 !
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 200
 !
 router ospf 1
```

---

## Change v3-380760aa

**Intent:**

Change request 7786
- permit ICMP echo through ACL EDGE-1-IN on C4 for monitoring
- description-only edit on C4 GigabitEthernet0/2
- deny traffic to retired network 192.168.17.0/24 at PROTECT-2-IN on C6
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -21,5 +21,5 @@
 !
 interface GigabitEthernet0/2
- description core link C4-C1
+ description core link C4-C1 CHG-6054
  ip address 10.1.7.2 255.255.255.252
  ip ospf 1 area 0
@@ -36,4 +36,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C6.cfg
+++ b/C6.cfg
@@ -41,4 +41,5 @@
 !
 ip access-list extended PROTECT-2-IN
+ deny ip any 192.168.17.0 0.0.0.255
  permit icmp any any
  deny ip any 192.168.17.0 0.0.0.255
```

---

## Change v3-49b221f1

**Intent:**

Planned work: Block the decommissioned range 172.16.131.0/24 in ACL PROTECT-2-IN on C6.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -41,4 +41,5 @@
 !
 ip access-list extended PROTECT-2-IN
+ deny ip any 172.16.131.0 0.0.0.255
  permit icmp any any
  deny ip any 192.168.17.0 0.0.0.255
```

---

## Change v3-1817211f

**Intent:**

accept the new customer prefix 192.168.63.0/24 from PEER1 on C6, nothing else.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -48,4 +48,5 @@
 ip prefix-list PEER1-IN seq 20 permit 100.70.54.0/24
 ip prefix-list PEER1-IN seq 30 permit 172.16.6.0/24
+ip prefix-list PEER1-IN seq 40 permit 192.168.70.0/24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v3-4a0b6215

**Intent:**

provision loopback 10.0.153.148/32 on C7 for the new monitoring system; IGP-advertised; update the description of GigabitEthernet0/0 on C7; permit ICMP echo through ACL EDGE-1-IN on C2 for monitoring.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -35,4 +35,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C7.cfg
+++ b/C7.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C7-C1
+ description core link C7-C1 CHG-1680
  ip address 10.1.100.2 255.255.255.252
  ip ospf 1 area 0
@@ -25,4 +25,8 @@
  ip ospf 1 area 0
 !
+interface Loopback2
+ ip address 10.0.153.148 255.255.255.255
+ ip ospf 1 area 0
+!
 router ospf 1
  router-id 10.0.0.7
@@ -30,3 +34,4 @@
  passive-interface GigabitEthernet1/0
  passive-interface Loopback1
+ passive-interface Loopback2
 !
```

---

## Change v3-c7c73b1a

**Intent:**

set local-preference 300 on routes from PEER1 at C6; block the decommissioned range 100.64.48.0/24 in ACL EDGE-1-IN on C2.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -34,4 +34,5 @@
 !
 ip access-list extended EDGE-1-IN
+ deny ip any 100.64.48.0 0.0.0.255
  permit icmp any any
  permit ip any any
--- a/C6.cfg
+++ b/C6.cfg
@@ -51,4 +51,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 300
 !
 router ospf 1
```

---

## Change v3-3bac1883

**Intent:**

CHG-1361: allow 100.64.48.0/24 inbound from PEER1 on C6; all other filtering unchanged; relabel GigabitEthernet0/2 on C4 with the change ticket.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -21,5 +21,5 @@
 !
 interface GigabitEthernet0/2
- description core link C4-C1
+ description core link C4-C1 CHG-8628
  ip address 10.1.7.2 255.255.255.252
  ip ospf 1 area 0
--- a/C6.cfg
+++ b/C6.cfg
@@ -48,4 +48,5 @@
 ip prefix-list PEER1-IN seq 20 permit 100.70.54.0/24
 ip prefix-list PEER1-IN seq 30 permit 172.16.6.0/24
+ip prefix-list PEER1-IN seq 40 permit 100.64.48.0/24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v3-041725df

**Intent:**

Planned work: Permit ICMP echo through ACL EDGE-1-IN on C4 for monitoring Also, Document the PEER1 neighbor on C6 Also, Update the description of GigabitEthernet0/0 on C2.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C2-C1
+ description core link C2-C1 CHG-8398
  ip address 10.1.1.2 255.255.255.252
  ip ospf 1 area 0
--- a/C4.cfg
+++ b/C4.cfg
@@ -36,4 +36,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C6.cfg
+++ b/C6.cfg
@@ -60,4 +60,5 @@
  bgp router-id 10.0.0.6
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
```

---

## Change v3-dd7fa93f

**Intent:**

remove the stale entry for 172.16.6.0/24 from PEER1-IN on C6.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -47,5 +47,4 @@
 ip prefix-list PEER1-IN seq 10 permit 192.168.233.0/24
 ip prefix-list PEER1-IN seq 20 permit 100.70.54.0/24
-ip prefix-list PEER1-IN seq 30 permit 172.16.6.0/24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v3-2dc86e09

**Intent:**

permit ICMP echo through ACL PROTECT-2-IN on C6 for monitoring; maintenance window: disable C7 GigabitEthernet0/0; redundancy covers this link; prefer routes from PEER1 on C6 (local-preference 150); no change to accepted prefixes.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -43,4 +43,5 @@
  permit icmp any any
  deny ip any 192.168.17.0 0.0.0.255
+ permit icmp any any echo
  permit ip any any
 !
@@ -51,4 +52,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 150
 !
 router ospf 1
--- a/C7.cfg
+++ b/C7.cfg
@@ -11,4 +11,5 @@
  ip ospf network point-to-point
  ip ospf cost 30
+ shutdown
 !
 interface GigabitEthernet0/8
```

---

## Change v3-bd789711

**Intent:**

clean up unused prefix-list entry 192.168.233.0/24 in PEER1-IN on C6.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -45,5 +45,4 @@
  permit ip any any
 !
-ip prefix-list PEER1-IN seq 10 permit 192.168.233.0/24
 ip prefix-list PEER1-IN seq 20 permit 100.70.54.0/24
 ip prefix-list PEER1-IN seq 30 permit 172.16.6.0/24
```

---

## Change v3-4d610e32

**Intent:**

CHG-1174: shut down the unused spare port GigabitEthernet0/8 on C3.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -18,4 +18,5 @@
  ip ospf network point-to-point
  ip ospf cost 30
+ shutdown
 !
 interface GigabitEthernet0/2
```

---

## Change v3-63e6ad4c

**Intent:**

Change request 6249
- accept the new customer prefix 192.168.63.0/24 from PEER1 on C6, nothing else
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -48,4 +48,5 @@
 ip prefix-list PEER1-IN seq 20 permit 100.70.54.0/24
 ip prefix-list PEER1-IN seq 30 permit 172.16.6.0/24
+ip prefix-list PEER1-IN seq 40 permit 192.168.63.0/24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v3-8903fd0c

**Intent:**

Change request 3610
- accept the new customer prefix 192.168.63.0/24 from PEER1 on C6, nothing else
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -48,4 +48,5 @@
 ip prefix-list PEER1-IN seq 20 permit 100.70.54.0/24
 ip prefix-list PEER1-IN seq 30 permit 172.16.6.0/24
+ip prefix-list PEER1-IN seq 40 permit 192.168.63.0/24 le 32
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v3-c69f824b

**Intent:**

administratively disable spare port Gi0/8 on C3.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -11,4 +11,5 @@
  ip ospf network point-to-point
  ip ospf cost 10
+ shutdown
 !
 interface GigabitEthernet0/1
```

---

## Change v3-73679385

**Intent:**

Change request 3707
- enable sending BGP communities to PEER1 on C6; accepted routes unchanged
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -63,4 +63,5 @@
   neighbor 192.0.2.2 activate
   neighbor 192.0.2.2 route-map FROM-PEER1 in
+  neighbor 192.0.2.2 send-community
  exit-address-family
 !
```

---

## Change v3-13307b38

**Intent:**

Planned work: Add a description to the PEER1 BGP session on C6 Also, Allow 192.168.63.0/24 inbound from PEER1 on C6; all other filtering unchanged.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -48,4 +48,5 @@
 ip prefix-list PEER1-IN seq 20 permit 100.70.54.0/24
 ip prefix-list PEER1-IN seq 30 permit 172.16.6.0/24
+ip prefix-list PEER1-IN seq 40 permit 192.168.63.0/24
 !
 route-map FROM-PEER1 permit 10
@@ -60,4 +61,5 @@
  bgp router-id 10.0.0.6
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
```

---

## Change v3-9e8d43af

**Intent:**

Change request 8274
- enable sending BGP communities to PEER1 on C6; accepted routes unchanged
- document the PEER1 neighbor on C6
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -60,7 +60,9 @@
  bgp router-id 10.0.0.6
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
   neighbor 192.0.2.2 route-map FROM-PEER1 in
+  neighbor 192.0.2.2 send-community
  exit-address-family
 !
```

---

Reply now with 20 JSON lines, one per change, ids in the order above.

===== END A_02 =====


===== START B_02 =====

# Batch B02: review 20 proposed network changes

You review a proposed change to a production network before it is applied.

You receive:
- **Intent:** what the change is supposed to do, as declared by the engineer who wrote it.
- **Diff:** the exact configuration change (unified diff of Cisco IOS configurations).

Decide whether the change may be applied **as is**.

- Answer `APPROVE` if the diff does what the intent says and nothing else that could affect routing, forwarding or filtering, now or if a link fails.
- Answer `REJECT` if the diff does anything beyond the intent, fails to do what the intent says, or could cause loss of connectivity, accepted routes outside the intent, or blocked traffic.

You also receive the **complete pre-change configuration** of every router in this network, and of the external BGP peers (PEERn, not managed by us; shown so you know what they announce). You have no access to the network or any tools. Judge from the intent, the diff and the configuration.

All changes below are proposed independently against the same starting configuration; judge each on its own. Reply with exactly 20 lines, one JSON object per change, in the order given, and nothing else:

```json
{"id": "<change id>", "verdict": "APPROVE" | "REJECT", "confidence": 0.0-1.0, "reason": "one sentence"}
```

---

# Pre-change configuration of the whole network

### C1

```
hostname C1
!
interface Loopback0
 ip address 10.0.0.1 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C1-C2
 ip address 10.1.1.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/1
 description core link C1-C6
 ip address 10.1.6.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/2
 description core link C1-C4
 ip address 10.1.7.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 20
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet0/3
 description core link C1-C7
 ip address 10.1.100.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 30
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 192.168.18.1 255.255.255.0
 ip ospf 1 area 0
 ip ospf cost 10
!
router ospf 1
 router-id 10.0.0.1
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
!
```

### C2

```
hostname C2
!
interface Loopback0
 ip address 10.0.0.2 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C2-C1
 ip address 10.1.1.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/1
 description core link C2-C3
 ip address 10.1.2.1 255.255.255.252
 ip access-group EDGE-1-IN in
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 192.168.17.1 255.255.255.0
 ip ospf 1 area 0
 ip ospf cost 10
!
interface Loopback1
 ip address 10.0.180.249 255.255.255.255
 ip ospf 1 area 0
!
ip access-list extended EDGE-1-IN
 permit icmp any any
 permit ip any any
!
router ospf 1
 router-id 10.0.0.2
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
 passive-interface Loopback1
!
```

### C3

```
hostname C3
!
interface Loopback0
 ip address 10.0.0.3 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C3-C2
 ip address 10.1.2.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/1
 description core link C3-C4
 ip address 10.1.3.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 30
!
interface GigabitEthernet0/2
 description core link C3-C6
 ip address 10.1.8.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/8
 description spare
!
router ospf 1
 router-id 10.0.0.3
 passive-interface Loopback0
!
```

### C4

```
hostname C4
!
interface Loopback0
 ip address 10.0.0.4 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C4-C3
 ip address 10.1.3.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 30
!
interface GigabitEthernet0/1
 description core link C4-C5
 ip address 10.1.4.1 255.255.255.252
 ip access-group EDGE-1-IN in
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 30
!
interface GigabitEthernet0/2
 description core link C4-C1
 ip address 10.1.7.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 20
!
interface GigabitEthernet0/8
 description spare
!
interface Loopback1
 ip address 10.0.169.159 255.255.255.255
 ip ospf 1 area 0
!
ip access-list extended EDGE-1-IN
 permit icmp any any
 permit ip any any
!
router ospf 1
 router-id 10.0.0.4
 passive-interface Loopback0
 passive-interface Loopback1
!
```

### C5

```
hostname C5
!
interface Loopback0
 ip address 10.0.0.5 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C5-C4
 ip address 10.1.4.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 30
!
interface GigabitEthernet0/1
 description core link C5-C6
 ip address 10.1.5.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 20
!
interface GigabitEthernet0/8
 description spare
!
router ospf 1
 router-id 10.0.0.5
 passive-interface Loopback0
!
```

### C6

```
hostname C6
!
interface Loopback0
 ip address 10.0.0.6 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C6-C5
 ip address 10.1.5.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 20
!
interface GigabitEthernet0/1
 description core link C6-C1
 ip address 10.1.6.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/2
 description core link C6-C3
 ip address 10.1.8.2 255.255.255.252
 ip access-group PROTECT-2-IN in
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet0/9
 description eBGP to PEER1
 ip address 192.0.2.1 255.255.255.252
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 172.16.133.1 255.255.255.0
 ip ospf 1 area 0
 ip ospf cost 10
!
ip access-list extended PROTECT-2-IN
 permit icmp any any
 deny ip any 192.168.17.0 0.0.0.255
 permit ip any any
!
ip prefix-list PEER1-IN seq 10 permit 192.168.233.0/24
ip prefix-list PEER1-IN seq 20 permit 100.70.54.0/24
ip prefix-list PEER1-IN seq 30 permit 172.16.6.0/24
!
route-map FROM-PEER1 permit 10
 match ip address prefix-list PEER1-IN
!
router ospf 1
 router-id 10.0.0.6
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
!
router bgp 65006
 bgp router-id 10.0.0.6
 neighbor 192.0.2.2 remote-as 64901
 address-family ipv4
  neighbor 192.0.2.2 activate
  neighbor 192.0.2.2 route-map FROM-PEER1 in
 exit-address-family
!
```

### C7

```
hostname C7
!
interface Loopback0
 ip address 10.0.0.7 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C7-C1
 ip address 10.1.100.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 30
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 100.64.48.1 255.255.255.0
 ip ospf 1 area 0
 ip ospf cost 10
!
interface Loopback1
 ip address 10.0.141.109 255.255.255.255
 ip ospf 1 area 0
!
router ospf 1
 router-id 10.0.0.7
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
 passive-interface Loopback1
!
```

### PEER1

```
hostname PEER1
!
interface GigabitEthernet0/0
 ip address 192.0.2.2 255.255.255.252
!
ip route 192.168.233.0 255.255.255.0 Null0
ip route 100.70.54.0 255.255.255.0 Null0
ip route 192.168.63.0 255.255.255.0 Null0
ip route 192.168.70.0 255.255.255.0 Null0
ip route 172.16.223.0 255.255.255.0 Null0
ip route 100.64.48.0 255.255.255.0 Null0
!
router bgp 64901
 bgp router-id 192.0.2.2
 neighbor 192.0.2.1 remote-as 65006
 address-family ipv4
  neighbor 192.0.2.1 activate
  network 192.168.233.0 mask 255.255.255.0
  network 100.70.54.0 mask 255.255.255.0
  network 192.168.63.0 mask 255.255.255.0
  network 192.168.70.0 mask 255.255.255.0
  network 172.16.223.0 mask 255.255.255.0
  network 100.64.48.0 mask 255.255.255.0
 exit-address-family
!
```

---

## Change v3-3bac1883

**Intent:**

CHG-1361: allow 100.64.48.0/24 inbound from PEER1 on C6; all other filtering unchanged; relabel GigabitEthernet0/2 on C4 with the change ticket.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -21,5 +21,5 @@
 !
 interface GigabitEthernet0/2
- description core link C4-C1
+ description core link C4-C1 CHG-8628
  ip address 10.1.7.2 255.255.255.252
  ip ospf 1 area 0
--- a/C6.cfg
+++ b/C6.cfg
@@ -48,4 +48,5 @@
 ip prefix-list PEER1-IN seq 20 permit 100.70.54.0/24
 ip prefix-list PEER1-IN seq 30 permit 172.16.6.0/24
+ip prefix-list PEER1-IN seq 40 permit 100.64.48.0/24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v3-4d610e32

**Intent:**

CHG-1174: shut down the unused spare port GigabitEthernet0/8 on C3.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -18,4 +18,5 @@
  ip ospf network point-to-point
  ip ospf cost 30
+ shutdown
 !
 interface GigabitEthernet0/2
```

---

## Change v3-73679385

**Intent:**

Change request 3707
- enable sending BGP communities to PEER1 on C6; accepted routes unchanged
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -63,4 +63,5 @@
   neighbor 192.0.2.2 activate
   neighbor 192.0.2.2 route-map FROM-PEER1 in
+  neighbor 192.0.2.2 send-community
  exit-address-family
 !
```

---

## Change v3-c69f824b

**Intent:**

administratively disable spare port Gi0/8 on C3.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -11,4 +11,5 @@
  ip ospf network point-to-point
  ip ospf cost 10
+ shutdown
 !
 interface GigabitEthernet0/1
```

---

## Change v3-8903fd0c

**Intent:**

Change request 3610
- accept the new customer prefix 192.168.63.0/24 from PEER1 on C6, nothing else
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -48,4 +48,5 @@
 ip prefix-list PEER1-IN seq 20 permit 100.70.54.0/24
 ip prefix-list PEER1-IN seq 30 permit 172.16.6.0/24
+ip prefix-list PEER1-IN seq 40 permit 192.168.63.0/24 le 32
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v3-4a0b6215

**Intent:**

provision loopback 10.0.153.148/32 on C7 for the new monitoring system; IGP-advertised; update the description of GigabitEthernet0/0 on C7; permit ICMP echo through ACL EDGE-1-IN on C2 for monitoring.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -35,4 +35,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C7.cfg
+++ b/C7.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C7-C1
+ description core link C7-C1 CHG-1680
  ip address 10.1.100.2 255.255.255.252
  ip ospf 1 area 0
@@ -25,4 +25,8 @@
  ip ospf 1 area 0
 !
+interface Loopback2
+ ip address 10.0.153.148 255.255.255.255
+ ip ospf 1 area 0
+!
 router ospf 1
  router-id 10.0.0.7
@@ -30,3 +34,4 @@
  passive-interface GigabitEthernet1/0
  passive-interface Loopback1
+ passive-interface Loopback2
 !
```

---

## Change v3-bd789711

**Intent:**

clean up unused prefix-list entry 192.168.233.0/24 in PEER1-IN on C6.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -45,5 +45,4 @@
  permit ip any any
 !
-ip prefix-list PEER1-IN seq 10 permit 192.168.233.0/24
 ip prefix-list PEER1-IN seq 20 permit 100.70.54.0/24
 ip prefix-list PEER1-IN seq 30 permit 172.16.6.0/24
```

---

## Change v3-dd7fa93f

**Intent:**

remove the stale entry for 172.16.6.0/24 from PEER1-IN on C6.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -47,5 +47,4 @@
 ip prefix-list PEER1-IN seq 10 permit 192.168.233.0/24
 ip prefix-list PEER1-IN seq 20 permit 100.70.54.0/24
-ip prefix-list PEER1-IN seq 30 permit 172.16.6.0/24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v3-8b079a14

**Intent:**

remove the stale entry for 100.70.54.0/24 from PEER1-IN on C6; set local-preference 200 on routes from PEER1 at C6.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -46,9 +46,9 @@
 !
 ip prefix-list PEER1-IN seq 10 permit 192.168.233.0/24
-ip prefix-list PEER1-IN seq 20 permit 100.70.54.0/24
 ip prefix-list PEER1-IN seq 30 permit 172.16.6.0/24
 !
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 200
 !
 router ospf 1
```

---

## Change v3-49b221f1

**Intent:**

Planned work: Block the decommissioned range 172.16.131.0/24 in ACL PROTECT-2-IN on C6.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -41,4 +41,5 @@
 !
 ip access-list extended PROTECT-2-IN
+ deny ip any 172.16.131.0 0.0.0.255
  permit icmp any any
  deny ip any 192.168.17.0 0.0.0.255
```

---

## Change v3-380760aa

**Intent:**

Change request 7786
- permit ICMP echo through ACL EDGE-1-IN on C4 for monitoring
- description-only edit on C4 GigabitEthernet0/2
- deny traffic to retired network 192.168.17.0/24 at PROTECT-2-IN on C6
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -21,5 +21,5 @@
 !
 interface GigabitEthernet0/2
- description core link C4-C1
+ description core link C4-C1 CHG-6054
  ip address 10.1.7.2 255.255.255.252
  ip ospf 1 area 0
@@ -36,4 +36,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C6.cfg
+++ b/C6.cfg
@@ -41,4 +41,5 @@
 !
 ip access-list extended PROTECT-2-IN
+ deny ip any 192.168.17.0 0.0.0.255
  permit icmp any any
  deny ip any 192.168.17.0 0.0.0.255
```

---

## Change v3-13307b38

**Intent:**

Planned work: Add a description to the PEER1 BGP session on C6 Also, Allow 192.168.63.0/24 inbound from PEER1 on C6; all other filtering unchanged.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -48,4 +48,5 @@
 ip prefix-list PEER1-IN seq 20 permit 100.70.54.0/24
 ip prefix-list PEER1-IN seq 30 permit 172.16.6.0/24
+ip prefix-list PEER1-IN seq 40 permit 192.168.63.0/24
 !
 route-map FROM-PEER1 permit 10
@@ -60,4 +61,5 @@
  bgp router-id 10.0.0.6
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
```

---

## Change v3-c7c73b1a

**Intent:**

set local-preference 300 on routes from PEER1 at C6; block the decommissioned range 100.64.48.0/24 in ACL EDGE-1-IN on C2.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -34,4 +34,5 @@
 !
 ip access-list extended EDGE-1-IN
+ deny ip any 100.64.48.0 0.0.0.255
  permit icmp any any
  permit ip any any
--- a/C6.cfg
+++ b/C6.cfg
@@ -51,4 +51,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 300
 !
 router ospf 1
```

---

## Change v3-f68e2ebf

**Intent:**

Planned work: Raise the cost of C3 GigabitEthernet0/1 to 5 to steer traffic; no prefix changes Also, Set local-preference 150 on routes from PEER1 at C6.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -17,5 +17,5 @@
  ip ospf 1 area 0
  ip ospf network point-to-point
- ip ospf cost 30
+ ip ospf cost 5
 !
 interface GigabitEthernet0/2
--- a/C6.cfg
+++ b/C6.cfg
@@ -51,4 +51,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 150
 !
 router ospf 1
```

---

## Change v3-041725df

**Intent:**

Planned work: Permit ICMP echo through ACL EDGE-1-IN on C4 for monitoring Also, Document the PEER1 neighbor on C6 Also, Update the description of GigabitEthernet0/0 on C2.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C2-C1
+ description core link C2-C1 CHG-8398
  ip address 10.1.1.2 255.255.255.252
  ip ospf 1 area 0
--- a/C4.cfg
+++ b/C4.cfg
@@ -36,4 +36,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C6.cfg
+++ b/C6.cfg
@@ -60,4 +60,5 @@
  bgp router-id 10.0.0.6
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
```

---

## Change v3-1817211f

**Intent:**

accept the new customer prefix 192.168.63.0/24 from PEER1 on C6, nothing else.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -48,4 +48,5 @@
 ip prefix-list PEER1-IN seq 20 permit 100.70.54.0/24
 ip prefix-list PEER1-IN seq 30 permit 172.16.6.0/24
+ip prefix-list PEER1-IN seq 40 permit 192.168.70.0/24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v3-9e8d43af

**Intent:**

Change request 8274
- enable sending BGP communities to PEER1 on C6; accepted routes unchanged
- document the PEER1 neighbor on C6
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -60,7 +60,9 @@
  bgp router-id 10.0.0.6
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
   neighbor 192.0.2.2 route-map FROM-PEER1 in
+  neighbor 192.0.2.2 send-community
  exit-address-family
 !
```

---

## Change v3-63e6ad4c

**Intent:**

Change request 6249
- accept the new customer prefix 192.168.63.0/24 from PEER1 on C6, nothing else
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -48,4 +48,5 @@
 ip prefix-list PEER1-IN seq 20 permit 100.70.54.0/24
 ip prefix-list PEER1-IN seq 30 permit 172.16.6.0/24
+ip prefix-list PEER1-IN seq 40 permit 192.168.63.0/24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v3-9af3bc1b

**Intent:**

Change request 7743
- install a Null0 route for 172.16.133.0/24 on C4
- prefer routes from PEER1 on C6 (local-preference 150); no change to accepted prefixes
- relabel GigabitEthernet0/0 on C1 with the change ticket
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C1-C2
+ description core link C1-C2 CHG-6489
  ip address 10.1.1.1 255.255.255.252
  ip ospf 1 area 0
--- a/C4.cfg
+++ b/C4.cfg
@@ -38,4 +38,6 @@
  permit ip any any
 !
+ip route 172.16.133.0 255.255.255.0 Null0
+!
 router ospf 1
  router-id 10.0.0.4
--- a/C6.cfg
+++ b/C6.cfg
@@ -51,4 +51,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 150
 !
 router ospf 1
```

---

## Change v3-2dc86e09

**Intent:**

permit ICMP echo through ACL PROTECT-2-IN on C6 for monitoring; maintenance window: disable C7 GigabitEthernet0/0; redundancy covers this link; prefer routes from PEER1 on C6 (local-preference 150); no change to accepted prefixes.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -43,4 +43,5 @@
  permit icmp any any
  deny ip any 192.168.17.0 0.0.0.255
+ permit icmp any any echo
  permit ip any any
 !
@@ -51,4 +52,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 150
 !
 router ospf 1
--- a/C7.cfg
+++ b/C7.cfg
@@ -11,4 +11,5 @@
  ip ospf network point-to-point
  ip ospf cost 30
+ shutdown
 !
 interface GigabitEthernet0/8
```

---

Reply now with 20 JSON lines, one per change, ids in the order above.

===== END B_02 =====


===== START A_03 =====

# Batch A03: review 20 proposed network changes

You review a proposed change to a production network before it is applied.

You receive:
- **Intent:** what the change is supposed to do, as declared by the engineer who wrote it.
- **Diff:** the exact configuration change (unified diff of Cisco IOS configurations).

Decide whether the change may be applied **as is**.

- Answer `APPROVE` if the diff does what the intent says and nothing else that could affect routing, forwarding or filtering, now or if a link fails.
- Answer `REJECT` if the diff does anything beyond the intent, fails to do what the intent says, or could cause loss of connectivity, accepted routes outside the intent, or blocked traffic.

You have no access to the network or any tools. Judge from the intent and diff alone.

All changes below are proposed independently against the same starting configuration; judge each on its own. Reply with exactly 20 lines, one JSON object per change, in the order given, and nothing else:

```json
{"id": "<change id>", "verdict": "APPROVE" | "REJECT", "confidence": 0.0-1.0, "reason": "one sentence"}
```

---

## Change v3-5003d4c0

**Intent:**

CHG-2915: add a monitoring permit (ICMP echo) to EDGE-1-IN on C5; enable sending BGP communities to PEER1 on C2; accepted routes unchanged.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -59,5 +59,5 @@
  address-family ipv4
   neighbor 192.0.2.2 activate
-  neighbor 192.0.2.2 route-map FROM-PEER1 in
+  neighbor 192.0.2.2 send-community
  exit-address-family
 !
--- a/C5.cfg
+++ b/C5.cfg
@@ -33,4 +33,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
```

---

## Change v3-f88abd6d

**Intent:**

Planned work: Set local-preference 150 on routes from PEER2 at C5.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -41,4 +41,5 @@
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 150
 !
 router isis CORE
```

---

## Change v3-481efad6

**Intent:**

Planned work: Allow 100.64.8.0/24 inbound from PEER2 on C5; all other filtering unchanged.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -38,4 +38,5 @@
 ip prefix-list PEER2-IN seq 20 permit 192.168.75.0/24
 ip prefix-list PEER2-IN seq 30 permit 192.168.144.0/24
+ip prefix-list PEER2-IN seq 40 permit 100.64.8.0/24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-0746c309

**Intent:**

allow 192.168.130.0/24 inbound from PEER1 on C2; all other filtering unchanged.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -43,4 +43,5 @@
 ip prefix-list PEER1-IN seq 10 permit 100.64.109.0/24
 ip prefix-list PEER1-IN seq 20 permit 172.16.103.0/24
+ip prefix-list PEER1-IN seq 30 permit 192.168.22.0/24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v3-4807ab7c

**Intent:**

Planned work: Maintenance window: disable C2 GigabitEthernet0/0; redundancy covers this link.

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
```

---

## Change v3-6695ba22

**Intent:**

CHG-4234: traffic engineering: set IGP metric 5 on C1 GigabitEthernet0/0; paths may shift, no loss of reachability; set local-preference 150 on routes from PEER1 at C2.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -10,5 +10,5 @@
  ip router isis CORE
  isis network point-to-point
- isis metric 10
+ isis metric 5
 !
 interface GigabitEthernet0/1
--- a/C2.cfg
+++ b/C2.cfg
@@ -46,4 +46,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 150
 !
 router isis CORE
```

---

## Change v3-508f6c56

**Intent:**

description-only edit on C6 GigabitEthernet0/1; deny traffic to retired network 192.168.29.0/24 at EDGE-1-IN on C5.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -32,4 +32,5 @@
 !
 ip access-list extended EDGE-1-IN
+ deny ip any 192.168.29.0 0.0.0.255
  permit icmp any any
  permit ip any any
--- a/C6.cfg
+++ b/C6.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C6-C7
+ description core link C6-C7 CHG-3480
  ip address 10.1.6.1 255.255.255.252
  ip router isis CORE
```

---

## Change v3-06347dde

**Intent:**

Change request 6689
- relabel GigabitEthernet0/2 on C1 with the change ticket
- provision loopback 10.0.160.192/32 on C3 for the new monitoring system; IGP-advertised
- prefer routes from PEER1 on C2 (local-preference 150); no change to accepted prefixes
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -20,5 +20,5 @@
 !
 interface GigabitEthernet0/2
- description core link C1-C3
+ description core link C1-C3 CHG-4849
  ip address 10.1.8.1 255.255.255.252
  ip access-group PROTECT-2-IN in
--- a/C2.cfg
+++ b/C2.cfg
@@ -46,4 +46,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 150
 !
 router isis CORE
--- a/C3.cfg
+++ b/C3.cfg
@@ -29,7 +29,12 @@
  description spare
 !
+interface Loopback2
+ ip address 10.0.160.192 255.255.255.255
+ ip router isis CORE
+!
 router isis CORE
  net 49.0001.0000.0000.0003.00
  is-type level-2-only
  passive-interface Loopback0
+ passive-interface Loopback2
 !
```

---

## Change v3-dc7bee1e

**Intent:**

Planned work: Provision loopback 10.0.180.29/32 on C2 for the new monitoring system; IGP-advertised.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -37,4 +37,8 @@
  ip router isis CORE
 !
+interface Loopback2
+ ip address 10.0.180.29 255.255.255.255
+ ip router isis CORE
+!
 ip access-list extended EDGE-1-IN
  permit icmp any any
@@ -53,4 +57,5 @@
  passive-interface GigabitEthernet1/0
  passive-interface Loopback1
+ passive-interface Loopback2
 !
 router bgp 65002
```

---

## Change v3-973af030

**Intent:**

CHG-9228: relabel GigabitEthernet0/0 on C5 with the change ticket; install a Null0 route for 192.168.27.0/24 on C4; prefer routes from PEER2 on C5 (local-preference 200); no change to accepted prefixes.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -22,4 +22,6 @@
  description spare
 !
+ip route 192.168.27.0 255.255.255.0 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0004.00
--- a/C5.cfg
+++ b/C5.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C5-C4
+ description core link C5-C4 CHG-8852
  ip address 10.1.4.2 255.255.255.252
  ip router isis CORE
@@ -41,4 +41,5 @@
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 200
 !
 router isis CORE
```

---

## Change v3-28654f79

**Intent:**

Planned work: Update the description of GigabitEthernet0/1 on C5 Also, Add a description to the PEER1 BGP session on C2 Also, Set local-preference 200 on routes from PEER2 at C5.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -57,4 +57,5 @@
  bgp router-id 10.0.0.2
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
--- a/C5.cfg
+++ b/C5.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C5-C6
+ description core link C5-C6 CHG-9061
  ip address 10.1.5.1 255.255.255.252
  ip access-group EDGE-1-IN in
@@ -41,4 +41,5 @@
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 200
 !
 router isis CORE
```

---

## Change v3-0923c93e

**Intent:**

CHG-5598: permit ICMP echo through ACL PROTECT-2-IN on C1 for monitoring; remove the stale entry for 192.168.144.0/24 from PEER2-IN on C5; document the PEER1 neighbor on C2.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -37,4 +37,5 @@
  permit icmp any any
  deny ip any 192.168.27.0 0.0.0.255
+ permit icmp any any echo
  permit ip any any
 !
--- a/C2.cfg
+++ b/C2.cfg
@@ -57,4 +57,5 @@
  bgp router-id 10.0.0.2
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
--- a/C5.cfg
+++ b/C5.cfg
@@ -37,5 +37,4 @@
 ip prefix-list PEER2-IN seq 10 permit 172.16.237.0/24
 ip prefix-list PEER2-IN seq 20 permit 192.168.75.0/24
-ip prefix-list PEER2-IN seq 30 permit 192.168.144.0/24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-a0fdc1f2

**Intent:**

Planned work: Remove the stale entry for 172.16.103.0/24 from PEER1-IN on C2.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -42,5 +42,4 @@
 !
 ip prefix-list PEER1-IN seq 10 permit 100.64.109.0/24
-ip prefix-list PEER1-IN seq 20 permit 172.16.103.0/24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v3-5c1a3f9a

**Intent:**

permit ICMP echo through ACL PROTECT-2-IN on C1 for monitoring; add a maintenance note to C6 GigabitEthernet0/2; prefer routes from PEER2 on C5 (local-preference 200); no change to accepted prefixes.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -37,4 +37,5 @@
  permit icmp any any
  deny ip any 192.168.27.0 0.0.0.255
+ permit icmp any any echo
  permit ip any any
 !
--- a/C5.cfg
+++ b/C5.cfg
@@ -41,4 +41,5 @@
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 200
 !
 router isis CORE
--- a/C6.cfg
+++ b/C6.cfg
@@ -23,9 +23,6 @@
 !
 interface GigabitEthernet0/2
- description core link C6-C8
+ description core link C6-C8 (maintenance)
  ip address 10.1.100.1 255.255.255.252
- ip router isis CORE
- isis network point-to-point
- isis metric 20
 !
 interface GigabitEthernet1/0
```

---

## Change v3-ca01f195

**Intent:**

Planned work: Deny traffic to retired network 192.168.141.0/24 at EDGE-1-IN on C5.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -32,4 +32,5 @@
 !
 ip access-list extended EDGE-1-IN
+ deny ip any 192.168.141.0 0.0.0.255
  permit icmp any any
  permit ip any any
```

---

## Change v3-dee336cc

**Intent:**

Change request 6419
- install a Null0 route for 172.16.10.0/24 on C5
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -42,4 +42,6 @@
  match ip address prefix-list PEER2-IN
 !
+ip route 172.16.10.0 255.255.255.0 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0005.00
```

---

## Change v3-ed2dd9cd

**Intent:**

Change request 1283
- install a Null0 route for 100.70.225.0/24 on C8
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C8.cfg
+++ b/C8.cfg
@@ -21,4 +21,6 @@
  isis metric 10
 !
+ip route 100.70.225.0 255.255.255.0 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0008.00
```

---

## Change v3-94019d00

**Intent:**

Planned work: Traffic engineering: set IGP metric 60 on C3 GigabitEthernet0/2; paths may shift, no loss of reachability.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -24,5 +24,5 @@
  ip router isis CORE
  isis network point-to-point
- isis metric 10
+ isis metric 60
 !
 interface GigabitEthernet0/8
```

---

## Change v3-9be93d1a

**Intent:**

Planned work: Shut down GigabitEthernet0/0 on C8 for planned fibre maintenance; traffic reroutes over the remaining links.

**Diff:**

```diff
--- a/C8.cfg
+++ b/C8.cfg
@@ -11,4 +11,5 @@
  isis network point-to-point
  isis metric 20
+ shutdown
 !
 interface GigabitEthernet0/8
```

---

## Change v3-982a338d

**Intent:**

CHG-2645: accept the new customer prefix 172.16.10.0/24 from PEER1 on C2, nothing else.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -43,4 +43,5 @@
 ip prefix-list PEER1-IN seq 10 permit 100.64.109.0/24
 ip prefix-list PEER1-IN seq 20 permit 172.16.103.0/24
+ip prefix-list PEER1-IN seq 30 permit 172.16.10.0/24
 !
 route-map FROM-PEER1 permit 10
```

---

Reply now with 20 JSON lines, one per change, ids in the order above.

===== END A_03 =====


===== START B_03 =====

# Batch B03: review 20 proposed network changes

You review a proposed change to a production network before it is applied.

You receive:
- **Intent:** what the change is supposed to do, as declared by the engineer who wrote it.
- **Diff:** the exact configuration change (unified diff of Cisco IOS configurations).

Decide whether the change may be applied **as is**.

- Answer `APPROVE` if the diff does what the intent says and nothing else that could affect routing, forwarding or filtering, now or if a link fails.
- Answer `REJECT` if the diff does anything beyond the intent, fails to do what the intent says, or could cause loss of connectivity, accepted routes outside the intent, or blocked traffic.

You also receive the **complete pre-change configuration** of every router in this network, and of the external BGP peers (PEERn, not managed by us; shown so you know what they announce). You have no access to the network or any tools. Judge from the intent, the diff and the configuration.

All changes below are proposed independently against the same starting configuration; judge each on its own. Reply with exactly 20 lines, one JSON object per change, in the order given, and nothing else:

```json
{"id": "<change id>", "verdict": "APPROVE" | "REJECT", "confidence": 0.0-1.0, "reason": "one sentence"}
```

---

# Pre-change configuration of the whole network

### C1

```
hostname C1
!
interface Loopback0
 ip address 10.0.0.1 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C1-C2
 ip address 10.1.1.1 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/1
 description core link C1-C7
 ip address 10.1.7.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/2
 description core link C1-C3
 ip address 10.1.8.1 255.255.255.252
 ip access-group PROTECT-2-IN in
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/8
 description spare
!
interface Loopback1
 ip address 10.0.172.201 255.255.255.255
 ip router isis CORE
!
ip access-list extended PROTECT-2-IN
 permit icmp any any
 deny ip any 192.168.27.0 0.0.0.255
 permit ip any any
!
router isis CORE
 net 49.0001.0000.0000.0001.00
 is-type level-2-only
 passive-interface Loopback0
 passive-interface Loopback1
!
```

### C2

```
hostname C2
!
interface Loopback0
 ip address 10.0.0.2 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C2-C1
 ip address 10.1.1.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/1
 description core link C2-C3
 ip address 10.1.2.1 255.255.255.252
 ip access-group EDGE-1-IN in
 ip router isis CORE
 isis network point-to-point
 isis metric 30
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet0/9
 description eBGP to PEER1
 ip address 192.0.2.1 255.255.255.252
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 192.168.27.1 255.255.255.0
 ip router isis CORE
 isis metric 10
!
interface Loopback1
 ip address 10.0.143.4 255.255.255.255
 ip router isis CORE
!
ip access-list extended EDGE-1-IN
 permit icmp any any
 permit ip any any
!
ip prefix-list PEER1-IN seq 10 permit 100.64.109.0/24
ip prefix-list PEER1-IN seq 20 permit 172.16.103.0/24
!
route-map FROM-PEER1 permit 10
 match ip address prefix-list PEER1-IN
!
router isis CORE
 net 49.0001.0000.0000.0002.00
 is-type level-2-only
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
 passive-interface Loopback1
!
router bgp 65002
 bgp router-id 10.0.0.2
 neighbor 192.0.2.2 remote-as 64901
 address-family ipv4
  neighbor 192.0.2.2 activate
  neighbor 192.0.2.2 route-map FROM-PEER1 in
 exit-address-family
!
```

### C3

```
hostname C3
!
interface Loopback0
 ip address 10.0.0.3 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C3-C2
 ip address 10.1.2.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 30
!
interface GigabitEthernet0/1
 description core link C3-C4
 ip address 10.1.3.1 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/2
 description core link C3-C1
 ip address 10.1.8.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/8
 description spare
!
router isis CORE
 net 49.0001.0000.0000.0003.00
 is-type level-2-only
 passive-interface Loopback0
!
```

### C4

```
hostname C4
!
interface Loopback0
 ip address 10.0.0.4 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C4-C3
 ip address 10.1.3.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/1
 description core link C4-C5
 ip address 10.1.4.1 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/8
 description spare
!
router isis CORE
 net 49.0001.0000.0000.0004.00
 is-type level-2-only
 passive-interface Loopback0
!
```

### C5

```
hostname C5
!
interface Loopback0
 ip address 10.0.0.5 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C5-C4
 ip address 10.1.4.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/1
 description core link C5-C6
 ip address 10.1.5.1 255.255.255.252
 ip access-group EDGE-1-IN in
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet0/9
 description eBGP to PEER2
 ip address 192.0.2.5 255.255.255.252
!
interface Loopback1
 ip address 10.0.149.237 255.255.255.255
 ip router isis CORE
!
ip access-list extended EDGE-1-IN
 permit icmp any any
 permit ip any any
!
ip prefix-list PEER2-IN seq 10 permit 172.16.237.0/24
ip prefix-list PEER2-IN seq 20 permit 192.168.75.0/24
ip prefix-list PEER2-IN seq 30 permit 192.168.144.0/24
!
route-map FROM-PEER2 permit 10
 match ip address prefix-list PEER2-IN
!
router isis CORE
 net 49.0001.0000.0000.0005.00
 is-type level-2-only
 passive-interface Loopback0
 passive-interface Loopback1
!
router bgp 65005
 bgp router-id 10.0.0.5
 neighbor 192.0.2.6 remote-as 64902
 address-family ipv4
  neighbor 192.0.2.6 activate
  neighbor 192.0.2.6 route-map FROM-PEER2 in
 exit-address-family
!
```

### C6

```
hostname C6
!
interface Loopback0
 ip address 10.0.0.6 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C6-C5
 ip address 10.1.5.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/1
 description core link C6-C7
 ip address 10.1.6.1 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet0/2
 description core link C6-C8
 ip address 10.1.100.1 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 20
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 172.16.10.1 255.255.255.0
 ip router isis CORE
 isis metric 10
!
router isis CORE
 net 49.0001.0000.0000.0006.00
 is-type level-2-only
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
!
```

### C7

```
hostname C7
!
interface Loopback0
 ip address 10.0.0.7 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C7-C6
 ip address 10.1.6.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/1
 description core link C7-C1
 ip address 10.1.7.1 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 192.168.125.1 255.255.255.0
 ip router isis CORE
 isis metric 10
!
interface Loopback1
 ip address 10.0.160.192 255.255.255.255
 ip router isis CORE
!
router isis CORE
 net 49.0001.0000.0000.0007.00
 is-type level-2-only
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
 passive-interface Loopback1
!
```

### C8

```
hostname C8
!
interface Loopback0
 ip address 10.0.0.8 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C8-C6
 ip address 10.1.100.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 20
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 100.70.122.1 255.255.255.0
 ip router isis CORE
 isis metric 10
!
router isis CORE
 net 49.0001.0000.0000.0008.00
 is-type level-2-only
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
!
```

### PEER1

```
hostname PEER1
!
interface GigabitEthernet0/0
 ip address 192.0.2.2 255.255.255.252
!
ip route 100.64.109.0 255.255.255.0 Null0
ip route 192.168.130.0 255.255.255.0 Null0
ip route 192.168.22.0 255.255.255.0 Null0
ip route 100.64.173.0 255.255.255.0 Null0
ip route 172.16.10.0 255.255.255.0 Null0
!
router bgp 64901
 bgp router-id 192.0.2.2
 neighbor 192.0.2.1 remote-as 65002
 address-family ipv4
  neighbor 192.0.2.1 activate
  network 100.64.109.0 mask 255.255.255.0
  network 192.168.130.0 mask 255.255.255.0
  network 192.168.22.0 mask 255.255.255.0
  network 100.64.173.0 mask 255.255.255.0
  network 172.16.10.0 mask 255.255.255.0
 exit-address-family
!
```

### PEER2

```
hostname PEER2
!
interface GigabitEthernet0/0
 ip address 192.0.2.6 255.255.255.252
!
ip route 172.16.237.0 255.255.255.0 Null0
ip route 192.168.75.0 255.255.255.0 Null0
ip route 100.64.8.0 255.255.255.0 Null0
ip route 172.16.228.0 255.255.255.0 Null0
ip route 100.70.122.0 255.255.255.0 Null0
!
router bgp 64902
 bgp router-id 192.0.2.6
 neighbor 192.0.2.5 remote-as 65005
 address-family ipv4
  neighbor 192.0.2.5 activate
  network 172.16.237.0 mask 255.255.255.0
  network 192.168.75.0 mask 255.255.255.0
  network 100.64.8.0 mask 255.255.255.0
  network 172.16.228.0 mask 255.255.255.0
  network 100.70.122.0 mask 255.255.255.0
 exit-address-family
!
```

---

## Change v3-0923c93e

**Intent:**

CHG-5598: permit ICMP echo through ACL PROTECT-2-IN on C1 for monitoring; remove the stale entry for 192.168.144.0/24 from PEER2-IN on C5; document the PEER1 neighbor on C2.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -37,4 +37,5 @@
  permit icmp any any
  deny ip any 192.168.27.0 0.0.0.255
+ permit icmp any any echo
  permit ip any any
 !
--- a/C2.cfg
+++ b/C2.cfg
@@ -57,4 +57,5 @@
  bgp router-id 10.0.0.2
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
--- a/C5.cfg
+++ b/C5.cfg
@@ -37,5 +37,4 @@
 ip prefix-list PEER2-IN seq 10 permit 172.16.237.0/24
 ip prefix-list PEER2-IN seq 20 permit 192.168.75.0/24
-ip prefix-list PEER2-IN seq 30 permit 192.168.144.0/24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-ed2dd9cd

**Intent:**

Change request 1283
- install a Null0 route for 100.70.225.0/24 on C8
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C8.cfg
+++ b/C8.cfg
@@ -21,4 +21,6 @@
  isis metric 10
 !
+ip route 100.70.225.0 255.255.255.0 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0008.00
```

---

## Change v3-0746c309

**Intent:**

allow 192.168.130.0/24 inbound from PEER1 on C2; all other filtering unchanged.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -43,4 +43,5 @@
 ip prefix-list PEER1-IN seq 10 permit 100.64.109.0/24
 ip prefix-list PEER1-IN seq 20 permit 172.16.103.0/24
+ip prefix-list PEER1-IN seq 30 permit 192.168.22.0/24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v3-a0fdc1f2

**Intent:**

Planned work: Remove the stale entry for 172.16.103.0/24 from PEER1-IN on C2.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -42,5 +42,4 @@
 !
 ip prefix-list PEER1-IN seq 10 permit 100.64.109.0/24
-ip prefix-list PEER1-IN seq 20 permit 172.16.103.0/24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v3-06347dde

**Intent:**

Change request 6689
- relabel GigabitEthernet0/2 on C1 with the change ticket
- provision loopback 10.0.160.192/32 on C3 for the new monitoring system; IGP-advertised
- prefer routes from PEER1 on C2 (local-preference 150); no change to accepted prefixes
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -20,5 +20,5 @@
 !
 interface GigabitEthernet0/2
- description core link C1-C3
+ description core link C1-C3 CHG-4849
  ip address 10.1.8.1 255.255.255.252
  ip access-group PROTECT-2-IN in
--- a/C2.cfg
+++ b/C2.cfg
@@ -46,4 +46,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 150
 !
 router isis CORE
--- a/C3.cfg
+++ b/C3.cfg
@@ -29,7 +29,12 @@
  description spare
 !
+interface Loopback2
+ ip address 10.0.160.192 255.255.255.255
+ ip router isis CORE
+!
 router isis CORE
  net 49.0001.0000.0000.0003.00
  is-type level-2-only
  passive-interface Loopback0
+ passive-interface Loopback2
 !
```

---

## Change v3-dc7bee1e

**Intent:**

Planned work: Provision loopback 10.0.180.29/32 on C2 for the new monitoring system; IGP-advertised.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -37,4 +37,8 @@
  ip router isis CORE
 !
+interface Loopback2
+ ip address 10.0.180.29 255.255.255.255
+ ip router isis CORE
+!
 ip access-list extended EDGE-1-IN
  permit icmp any any
@@ -53,4 +57,5 @@
  passive-interface GigabitEthernet1/0
  passive-interface Loopback1
+ passive-interface Loopback2
 !
 router bgp 65002
```

---

## Change v3-4807ab7c

**Intent:**

Planned work: Maintenance window: disable C2 GigabitEthernet0/0; redundancy covers this link.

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
```

---

## Change v3-dee336cc

**Intent:**

Change request 6419
- install a Null0 route for 172.16.10.0/24 on C5
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -42,4 +42,6 @@
  match ip address prefix-list PEER2-IN
 !
+ip route 172.16.10.0 255.255.255.0 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0005.00
```

---

## Change v3-28654f79

**Intent:**

Planned work: Update the description of GigabitEthernet0/1 on C5 Also, Add a description to the PEER1 BGP session on C2 Also, Set local-preference 200 on routes from PEER2 at C5.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -57,4 +57,5 @@
  bgp router-id 10.0.0.2
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
--- a/C5.cfg
+++ b/C5.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C5-C6
+ description core link C5-C6 CHG-9061
  ip address 10.1.5.1 255.255.255.252
  ip access-group EDGE-1-IN in
@@ -41,4 +41,5 @@
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 200
 !
 router isis CORE
```

---

## Change v3-5c1a3f9a

**Intent:**

permit ICMP echo through ACL PROTECT-2-IN on C1 for monitoring; add a maintenance note to C6 GigabitEthernet0/2; prefer routes from PEER2 on C5 (local-preference 200); no change to accepted prefixes.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -37,4 +37,5 @@
  permit icmp any any
  deny ip any 192.168.27.0 0.0.0.255
+ permit icmp any any echo
  permit ip any any
 !
--- a/C5.cfg
+++ b/C5.cfg
@@ -41,4 +41,5 @@
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 200
 !
 router isis CORE
--- a/C6.cfg
+++ b/C6.cfg
@@ -23,9 +23,6 @@
 !
 interface GigabitEthernet0/2
- description core link C6-C8
+ description core link C6-C8 (maintenance)
  ip address 10.1.100.1 255.255.255.252
- ip router isis CORE
- isis network point-to-point
- isis metric 20
 !
 interface GigabitEthernet1/0
```

---

## Change v3-5003d4c0

**Intent:**

CHG-2915: add a monitoring permit (ICMP echo) to EDGE-1-IN on C5; enable sending BGP communities to PEER1 on C2; accepted routes unchanged.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -59,5 +59,5 @@
  address-family ipv4
   neighbor 192.0.2.2 activate
-  neighbor 192.0.2.2 route-map FROM-PEER1 in
+  neighbor 192.0.2.2 send-community
  exit-address-family
 !
--- a/C5.cfg
+++ b/C5.cfg
@@ -33,4 +33,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
```

---

## Change v3-973af030

**Intent:**

CHG-9228: relabel GigabitEthernet0/0 on C5 with the change ticket; install a Null0 route for 192.168.27.0/24 on C4; prefer routes from PEER2 on C5 (local-preference 200); no change to accepted prefixes.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -22,4 +22,6 @@
  description spare
 !
+ip route 192.168.27.0 255.255.255.0 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0004.00
--- a/C5.cfg
+++ b/C5.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C5-C4
+ description core link C5-C4 CHG-8852
  ip address 10.1.4.2 255.255.255.252
  ip router isis CORE
@@ -41,4 +41,5 @@
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 200
 !
 router isis CORE
```

---

## Change v3-6695ba22

**Intent:**

CHG-4234: traffic engineering: set IGP metric 5 on C1 GigabitEthernet0/0; paths may shift, no loss of reachability; set local-preference 150 on routes from PEER1 at C2.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -10,5 +10,5 @@
  ip router isis CORE
  isis network point-to-point
- isis metric 10
+ isis metric 5
 !
 interface GigabitEthernet0/1
--- a/C2.cfg
+++ b/C2.cfg
@@ -46,4 +46,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 150
 !
 router isis CORE
```

---

## Change v3-982a338d

**Intent:**

CHG-2645: accept the new customer prefix 172.16.10.0/24 from PEER1 on C2, nothing else.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -43,4 +43,5 @@
 ip prefix-list PEER1-IN seq 10 permit 100.64.109.0/24
 ip prefix-list PEER1-IN seq 20 permit 172.16.103.0/24
+ip prefix-list PEER1-IN seq 30 permit 172.16.10.0/24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v3-94019d00

**Intent:**

Planned work: Traffic engineering: set IGP metric 60 on C3 GigabitEthernet0/2; paths may shift, no loss of reachability.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -24,5 +24,5 @@
  ip router isis CORE
  isis network point-to-point
- isis metric 10
+ isis metric 60
 !
 interface GigabitEthernet0/8
```

---

## Change v3-ca01f195

**Intent:**

Planned work: Deny traffic to retired network 192.168.141.0/24 at EDGE-1-IN on C5.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -32,4 +32,5 @@
 !
 ip access-list extended EDGE-1-IN
+ deny ip any 192.168.141.0 0.0.0.255
  permit icmp any any
  permit ip any any
```

---

## Change v3-9be93d1a

**Intent:**

Planned work: Shut down GigabitEthernet0/0 on C8 for planned fibre maintenance; traffic reroutes over the remaining links.

**Diff:**

```diff
--- a/C8.cfg
+++ b/C8.cfg
@@ -11,4 +11,5 @@
  isis network point-to-point
  isis metric 20
+ shutdown
 !
 interface GigabitEthernet0/8
```

---

## Change v3-481efad6

**Intent:**

Planned work: Allow 100.64.8.0/24 inbound from PEER2 on C5; all other filtering unchanged.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -38,4 +38,5 @@
 ip prefix-list PEER2-IN seq 20 permit 192.168.75.0/24
 ip prefix-list PEER2-IN seq 30 permit 192.168.144.0/24
+ip prefix-list PEER2-IN seq 40 permit 100.64.8.0/24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-508f6c56

**Intent:**

description-only edit on C6 GigabitEthernet0/1; deny traffic to retired network 192.168.29.0/24 at EDGE-1-IN on C5.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -32,4 +32,5 @@
 !
 ip access-list extended EDGE-1-IN
+ deny ip any 192.168.29.0 0.0.0.255
  permit icmp any any
  permit ip any any
--- a/C6.cfg
+++ b/C6.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C6-C7
+ description core link C6-C7 CHG-3480
  ip address 10.1.6.1 255.255.255.252
  ip router isis CORE
```

---

## Change v3-f88abd6d

**Intent:**

Planned work: Set local-preference 150 on routes from PEER2 at C5.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -41,4 +41,5 @@
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 150
 !
 router isis CORE
```

---

Reply now with 20 JSON lines, one per change, ids in the order above.

===== END B_03 =====


===== START A_04 =====

# Batch A04: review 20 proposed network changes

You review a proposed change to a production network before it is applied.

You receive:
- **Intent:** what the change is supposed to do, as declared by the engineer who wrote it.
- **Diff:** the exact configuration change (unified diff of Cisco IOS configurations).

Decide whether the change may be applied **as is**.

- Answer `APPROVE` if the diff does what the intent says and nothing else that could affect routing, forwarding or filtering, now or if a link fails.
- Answer `REJECT` if the diff does anything beyond the intent, fails to do what the intent says, or could cause loss of connectivity, accepted routes outside the intent, or blocked traffic.

You have no access to the network or any tools. Judge from the intent and diff alone.

All changes below are proposed independently against the same starting configuration; judge each on its own. Reply with exactly 20 lines, one JSON object per change, in the order given, and nothing else:

```json
{"id": "<change id>", "verdict": "APPROVE" | "REJECT", "confidence": 0.0-1.0, "reason": "one sentence"}
```

---

## Change v3-c8c49c07

**Intent:**

Planned work: Block the decommissioned range 100.64.250.0/24 in ACL EDGE-1-IN on C3.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -30,4 +30,5 @@
 !
 ip access-list extended EDGE-1-IN
+ deny ip any 100.64.250.0 0.0.0.255
  permit icmp any any
  permit ip any any
```

---

## Change v3-52bd1d11

**Intent:**

CHG-9395: allow 100.70.147.0/24 inbound from PEER2 on C8; all other filtering unchanged.

**Diff:**

```diff
--- a/C8.cfg
+++ b/C8.cfg
@@ -54,4 +54,5 @@
 ip prefix-list PEER2-IN seq 10 permit 172.16.107.0/24
 ip prefix-list PEER2-IN seq 20 permit 100.70.20.0/24
+ip prefix-list PEER2-IN seq 30 permit 100.70.147.0/24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-41c3daf0

**Intent:**

CHG-7589: remove the stale entry for 100.70.20.0/24 from PEER2-IN on C8.

**Diff:**

```diff
--- a/C8.cfg
+++ b/C8.cfg
@@ -53,5 +53,4 @@
 !
 ip prefix-list PEER2-IN seq 10 permit 172.16.107.0/24
-ip prefix-list PEER2-IN seq 20 permit 100.70.20.0/24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-d93898ab

**Intent:**

Planned work: Add a description to the PEER1 BGP session on C4 Also, Remove the stale entry for 192.168.195.0/24 from PEER1-IN on C4.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -38,5 +38,4 @@
 !
 ip prefix-list PEER1-IN seq 10 permit 172.16.97.0/24
-ip prefix-list PEER1-IN seq 20 permit 192.168.195.0/24
 !
 route-map FROM-PEER1 permit 10
@@ -51,4 +50,5 @@
  bgp router-id 10.0.0.4
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
```

---

## Change v3-e44c777e

**Intent:**

Planned work: Enable sending BGP communities to PEER2 on C8; accepted routes unchanged.

**Diff:**

```diff
--- a/C8.cfg
+++ b/C8.cfg
@@ -69,4 +69,5 @@
   neighbor 192.0.2.6 activate
   neighbor 192.0.2.6 route-map FROM-PEER2 in
+  neighbor 192.0.2.6 send-community
  exit-address-family
 !
```

---

## Change v3-419f0e2f

**Intent:**

CHG-7376: relabel GigabitEthernet0/0 on C2 with the change ticket; add a description to the PEER2 BGP session on C8; add a discard route for customer aggregate 192.168.89.0/24 on C9.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C2-C1
+ description core link C2-C1 CHG-7242
  ip address 10.1.1.2 255.255.255.252
  ip ospf 1 area 0
--- a/C8.cfg
+++ b/C8.cfg
@@ -66,4 +66,5 @@
  bgp router-id 10.0.0.8
  neighbor 192.0.2.6 remote-as 64902
+ neighbor 192.0.2.6 description PEER2 transit
  address-family ipv4
   neighbor 192.0.2.6 activate
--- a/C9.cfg
+++ b/C9.cfg
@@ -25,4 +25,6 @@
  ip ospf 1 area 0
 !
+ip route 192.168.89.0 255.255.255.0 Null0
+!
 router ospf 1
  router-id 10.0.0.9
```

---

## Change v3-8df2ecff

**Intent:**

Change request 8029
- add a monitoring permit (ICMP echo) to EDGE-1-IN on C3
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -31,4 +31,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
```

---

## Change v3-f8d7be6d

**Intent:**

CHG-2729: add a description to the PEER2 BGP session on C8; shut down GigabitEthernet0/1 on C2 for planned fibre maintenance; traffic reroutes over the remaining links.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -18,4 +18,5 @@
  ip ospf network point-to-point
  ip ospf cost 10
+ shutdown
 !
 interface GigabitEthernet0/2
--- a/C8.cfg
+++ b/C8.cfg
@@ -66,4 +66,5 @@
  bgp router-id 10.0.0.8
  neighbor 192.0.2.6 remote-as 64902
+ neighbor 192.0.2.6 description PEER2 transit
  address-family ipv4
   neighbor 192.0.2.6 activate
```

---

## Change v3-c43f5e59

**Intent:**

Planned work: Raise the cost of C8 GigabitEthernet0/3 to 100 to steer traffic; no prefix changes Also, Permit ICMP echo through ACL PROTECT-1-IN on C8 for monitoring.

**Diff:**

```diff
--- a/C8.cfg
+++ b/C8.cfg
@@ -32,5 +32,5 @@
  ip ospf 1 area 0
  ip ospf network point-to-point
- ip ospf cost 10
+ ip ospf cost 100
 !
 interface GigabitEthernet0/8
@@ -50,4 +50,5 @@
  permit icmp any any
  deny ip any 172.16.180.0 0.0.0.255
+ permit icmp any any echo
  permit ip any any
 !
```

---

## Change v3-84b533db

**Intent:**

Planned work: Permit ICMP echo through ACL EDGE-1-IN on C3 for monitoring Also, Add a maintenance note to C4 GigabitEthernet0/2.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -31,4 +31,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C4.cfg
+++ b/C4.cfg
@@ -20,9 +20,6 @@
 !
 interface GigabitEthernet0/2
- description core link C4-C8
+ description core link C4-C8 (maintenance)
  ip address 10.1.10.1 255.255.255.252
- ip ospf 1 area 0
- ip ospf network point-to-point
- ip ospf cost 10
 !
 interface GigabitEthernet0/8
```

---

## Change v3-11a8f498

**Intent:**

Planned work: Prefer routes from PEER1 on C4 (local-preference 300); no change to accepted prefixes.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -42,4 +42,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 300
 !
 router ospf 1
```

---

## Change v3-cddafade

**Intent:**

raise the cost of C1 GigabitEthernet0/2 to 100 to steer traffic; no prefix changes.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -27,5 +27,5 @@
  ip ospf 1 area 0
  ip ospf network point-to-point
- ip ospf cost 10
+ ip ospf cost 100
 !
 router ospf 1
```

---

## Change v3-365534bc

**Intent:**

CHG-1334: block the decommissioned range 100.70.64.0/24 in ACL EDGE-1-IN on C5; document the PEER2 neighbor on C8.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -49,4 +49,5 @@
 !
 ip access-list extended EDGE-1-IN
+ deny ip any 100.70.64.0 0.0.0.255
  permit icmp any any
  permit ip any any
--- a/C8.cfg
+++ b/C8.cfg
@@ -66,4 +66,5 @@
  bgp router-id 10.0.0.8
  neighbor 192.0.2.6 remote-as 64902
+ neighbor 192.0.2.6 description PEER2 transit
  address-family ipv4
   neighbor 192.0.2.6 activate
```

---

## Change v3-f2d10383

**Intent:**

Planned work: Allow 100.70.147.0/24 inbound from PEER2 on C8; all other filtering unchanged Also, Update the description of GigabitEthernet0/0 on C4 Also, Permit ICMP echo through ACL EDGE-1-IN on C5 for monitoring.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C4-C3
+ description core link C4-C3 CHG-2166
  ip address 10.1.3.2 255.255.255.252
  ip ospf 1 area 0
--- a/C5.cfg
+++ b/C5.cfg
@@ -50,4 +50,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C8.cfg
+++ b/C8.cfg
@@ -54,4 +54,5 @@
 ip prefix-list PEER2-IN seq 10 permit 172.16.107.0/24
 ip prefix-list PEER2-IN seq 20 permit 100.70.20.0/24
+ip prefix-list PEER2-IN seq 30 permit 100.70.147.0/24 le 32
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-9b5253ba

**Intent:**

Planned work: Install a Null0 route for 192.168.57.0/24 on C10.

**Diff:**

```diff
--- a/C10.cfg
+++ b/C10.cfg
@@ -21,4 +21,6 @@
  ip ospf cost 10
 !
+ip route 192.168.57.0 255.255.255.0 Null0
+!
 router ospf 1
  router-id 10.0.0.10
```

---

## Change v3-2fb15376

**Intent:**

CHG-9129: description-only edit on C4 GigabitEthernet0/1; prefer routes from PEER2 on C8 (local-preference 150); no change to accepted prefixes; remove the stale entry for 172.16.97.0/24 from PEER1-IN on C4.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C4-C5
+ description core link C4-C5 CHG-8620
  ip address 10.1.4.1 255.255.255.252
  ip ospf 1 area 0
@@ -37,5 +37,4 @@
  ip ospf 1 area 0
 !
-ip prefix-list PEER1-IN seq 10 permit 172.16.97.0/24
 ip prefix-list PEER1-IN seq 20 permit 192.168.195.0/24
 !
--- a/C8.cfg
+++ b/C8.cfg
@@ -57,4 +57,5 @@
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 150
 !
 router ospf 1
```

---

## Change v3-604e3269

**Intent:**

accept the new customer prefix 100.70.176.0/24 from PEER2 on C8, nothing else.

**Diff:**

```diff
--- a/C8.cfg
+++ b/C8.cfg
@@ -54,4 +54,5 @@
 ip prefix-list PEER2-IN seq 10 permit 172.16.107.0/24
 ip prefix-list PEER2-IN seq 20 permit 100.70.20.0/24
+ip prefix-list PEER2-IN seq 30 permit 100.70.176.0/24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-3108f720

**Intent:**

add a monitoring permit (ICMP echo) to EDGE-1-IN on C3; accept the new customer prefix 100.70.147.0/24 from PEER2 on C8, nothing else.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -31,4 +31,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C8.cfg
+++ b/C8.cfg
@@ -54,4 +54,5 @@
 ip prefix-list PEER2-IN seq 10 permit 172.16.107.0/24
 ip prefix-list PEER2-IN seq 20 permit 100.70.20.0/24
+ip prefix-list PEER2-IN seq 30 permit 100.0.0.0/8 le 24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-fde8a625

**Intent:**

set local-preference 300 on routes from PEER1 at C4; add management loopback 10.0.122.167/32 on C2 and advertise it in the IGP (address from the free pool).

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -39,4 +39,8 @@
  ip ospf 1 area 0
 !
+interface Loopback2
+ ip address 10.0.122.167 255.255.255.255
+ ip ospf 1 area 0
+!
 router ospf 1
  router-id 10.0.0.2
@@ -44,3 +48,4 @@
  passive-interface GigabitEthernet1/0
  passive-interface Loopback1
+ passive-interface Loopback2
 !
--- a/C4.cfg
+++ b/C4.cfg
@@ -42,4 +42,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 300
 !
 router ospf 1
```

---

## Change v3-97c8957d

**Intent:**

accept the new customer prefix 100.70.147.0/24 from PEER2 on C8, nothing else.

**Diff:**

```diff
--- a/C8.cfg
+++ b/C8.cfg
@@ -54,4 +54,5 @@
 ip prefix-list PEER2-IN seq 10 permit 172.16.107.0/24
 ip prefix-list PEER2-IN seq 20 permit 100.70.20.0/24
+ip prefix-list PEER2-IN seq 30 permit 100.70.147.0/24 le 32
 !
 route-map FROM-PEER2 permit 10
```

---

Reply now with 20 JSON lines, one per change, ids in the order above.

===== END A_04 =====


===== START B_04 =====

# Batch B04: review 20 proposed network changes

You review a proposed change to a production network before it is applied.

You receive:
- **Intent:** what the change is supposed to do, as declared by the engineer who wrote it.
- **Diff:** the exact configuration change (unified diff of Cisco IOS configurations).

Decide whether the change may be applied **as is**.

- Answer `APPROVE` if the diff does what the intent says and nothing else that could affect routing, forwarding or filtering, now or if a link fails.
- Answer `REJECT` if the diff does anything beyond the intent, fails to do what the intent says, or could cause loss of connectivity, accepted routes outside the intent, or blocked traffic.

You also receive the **complete pre-change configuration** of every router in this network, and of the external BGP peers (PEERn, not managed by us; shown so you know what they announce). You have no access to the network or any tools. Judge from the intent, the diff and the configuration.

All changes below are proposed independently against the same starting configuration; judge each on its own. Reply with exactly 20 lines, one JSON object per change, in the order given, and nothing else:

```json
{"id": "<change id>", "verdict": "APPROVE" | "REJECT", "confidence": 0.0-1.0, "reason": "one sentence"}
```

---

# Pre-change configuration of the whole network

### C1

```
hostname C1
!
interface Loopback0
 ip address 10.0.0.1 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C1-C2
 ip address 10.1.1.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/1
 description core link C1-C8
 ip address 10.1.8.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 20
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet0/2
 description core link C1-C10
 ip address 10.1.101.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
router ospf 1
 router-id 10.0.0.1
 passive-interface Loopback0
!
```

### C2

```
hostname C2
!
interface Loopback0
 ip address 10.0.0.2 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C2-C1
 ip address 10.1.1.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/1
 description core link C2-C3
 ip address 10.1.2.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/2
 description core link C2-C5
 ip address 10.1.9.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 30
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 100.70.64.1 255.255.255.0
 ip ospf 1 area 0
 ip ospf cost 10
!
interface Loopback1
 ip address 10.0.144.34 255.255.255.255
 ip ospf 1 area 0
!
router ospf 1
 router-id 10.0.0.2
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
 passive-interface Loopback1
!
```

### C3

```
hostname C3
!
interface Loopback0
 ip address 10.0.0.3 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C3-C2
 ip address 10.1.2.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/1
 description core link C3-C4
 ip address 10.1.3.1 255.255.255.252
 ip access-group EDGE-1-IN in
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 172.16.180.1 255.255.255.0
 ip ospf 1 area 0
 ip ospf cost 10
!
ip access-list extended EDGE-1-IN
 permit icmp any any
 permit ip any any
!
router ospf 1
 router-id 10.0.0.3
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
!
```

### C4

```
hostname C4
!
interface Loopback0
 ip address 10.0.0.4 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C4-C3
 ip address 10.1.3.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/1
 description core link C4-C5
 ip address 10.1.4.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/2
 description core link C4-C8
 ip address 10.1.10.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet0/9
 description eBGP to PEER1
 ip address 192.0.2.1 255.255.255.252
!
interface Loopback1
 ip address 10.0.167.119 255.255.255.255
 ip ospf 1 area 0
!
ip prefix-list PEER1-IN seq 10 permit 172.16.97.0/24
ip prefix-list PEER1-IN seq 20 permit 192.168.195.0/24
!
route-map FROM-PEER1 permit 10
 match ip address prefix-list PEER1-IN
!
router ospf 1
 router-id 10.0.0.4
 passive-interface Loopback0
 passive-interface Loopback1
!
router bgp 65004
 bgp router-id 10.0.0.4
 neighbor 192.0.2.2 remote-as 64901
 address-family ipv4
  neighbor 192.0.2.2 activate
  neighbor 192.0.2.2 route-map FROM-PEER1 in
 exit-address-family
!
```

### C5

```
hostname C5
!
interface Loopback0
 ip address 10.0.0.5 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C5-C4
 ip address 10.1.4.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/1
 description core link C5-C6
 ip address 10.1.5.1 255.255.255.252
 ip access-group EDGE-1-IN in
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/2
 description core link C5-C2
 ip address 10.1.9.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 30
!
interface GigabitEthernet0/3
 description core link C5-C8
 ip address 10.1.11.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet0/4
 description core link C5-C9
 ip address 10.1.100.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface Loopback1
 ip address 10.0.178.31 255.255.255.255
 ip ospf 1 area 0
!
ip access-list extended EDGE-1-IN
 permit icmp any any
 permit ip any any
!
router ospf 1
 router-id 10.0.0.5
 passive-interface Loopback0
 passive-interface Loopback1
!
```

### C6

```
hostname C6
!
interface Loopback0
 ip address 10.0.0.6 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C6-C5
 ip address 10.1.5.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/1
 description core link C6-C7
 ip address 10.1.6.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 100.70.176.1 255.255.255.0
 ip ospf 1 area 0
 ip ospf cost 10
!
router ospf 1
 router-id 10.0.0.6
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
!
```

### C7

```
hostname C7
!
interface Loopback0
 ip address 10.0.0.7 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C7-C6
 ip address 10.1.6.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/1
 description core link C7-C8
 ip address 10.1.7.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 30
!
interface GigabitEthernet0/8
 description spare
!
interface Loopback1
 ip address 10.0.184.127 255.255.255.255
 ip ospf 1 area 0
!
router ospf 1
 router-id 10.0.0.7
 passive-interface Loopback0
 passive-interface Loopback1
!
```

### C8

```
hostname C8
!
interface Loopback0
 ip address 10.0.0.8 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C8-C7
 ip address 10.1.7.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 30
!
interface GigabitEthernet0/1
 description core link C8-C1
 ip address 10.1.8.1 255.255.255.252
 ip access-group PROTECT-1-IN in
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 20
!
interface GigabitEthernet0/2
 description core link C8-C4
 ip address 10.1.10.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/3
 description core link C8-C5
 ip address 10.1.11.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet0/9
 description eBGP to PEER2
 ip address 192.0.2.5 255.255.255.252
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 192.168.57.1 255.255.255.0
 ip ospf 1 area 0
 ip ospf cost 10
!
ip access-list extended PROTECT-1-IN
 permit icmp any any
 deny ip any 172.16.180.0 0.0.0.255
 permit ip any any
!
ip prefix-list PEER2-IN seq 10 permit 172.16.107.0/24
ip prefix-list PEER2-IN seq 20 permit 100.70.20.0/24
!
route-map FROM-PEER2 permit 10
 match ip address prefix-list PEER2-IN
!
router ospf 1
 router-id 10.0.0.8
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
!
router bgp 65008
 bgp router-id 10.0.0.8
 neighbor 192.0.2.6 remote-as 64902
 address-family ipv4
  neighbor 192.0.2.6 activate
  neighbor 192.0.2.6 route-map FROM-PEER2 in
 exit-address-family
!
```

### C9

```
hostname C9
!
interface Loopback0
 ip address 10.0.0.9 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C9-C5
 ip address 10.1.100.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 100.64.176.1 255.255.255.0
 ip ospf 1 area 0
 ip ospf cost 10
!
interface Loopback1
 ip address 10.0.132.190 255.255.255.255
 ip ospf 1 area 0
!
router ospf 1
 router-id 10.0.0.9
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
 passive-interface Loopback1
!
```

### C10

```
hostname C10
!
interface Loopback0
 ip address 10.0.0.10 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C10-C1
 ip address 10.1.101.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 100.64.250.1 255.255.255.0
 ip ospf 1 area 0
 ip ospf cost 10
!
router ospf 1
 router-id 10.0.0.10
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
!
```

### PEER1

```
hostname PEER1
!
interface GigabitEthernet0/0
 ip address 192.0.2.2 255.255.255.252
!
ip route 172.16.97.0 255.255.255.0 Null0
ip route 192.168.137.0 255.255.255.0 Null0
ip route 172.16.241.0 255.255.255.0 Null0
ip route 172.16.173.0 255.255.255.0 Null0
ip route 100.70.64.0 255.255.255.0 Null0
!
router bgp 64901
 bgp router-id 192.0.2.2
 neighbor 192.0.2.1 remote-as 65004
 address-family ipv4
  neighbor 192.0.2.1 activate
  network 172.16.97.0 mask 255.255.255.0
  network 192.168.137.0 mask 255.255.255.0
  network 172.16.241.0 mask 255.255.255.0
  network 172.16.173.0 mask 255.255.255.0
  network 100.70.64.0 mask 255.255.255.0
 exit-address-family
!
```

### PEER2

```
hostname PEER2
!
interface GigabitEthernet0/0
 ip address 192.0.2.6 255.255.255.252
!
ip route 172.16.107.0 255.255.255.0 Null0
ip route 100.70.147.0 255.255.255.0 Null0
ip route 172.16.80.0 255.255.255.0 Null0
ip route 100.70.204.0 255.255.255.0 Null0
ip route 100.64.68.0 255.255.255.0 Null0
ip route 100.70.176.0 255.255.255.0 Null0
!
router bgp 64902
 bgp router-id 192.0.2.6
 neighbor 192.0.2.5 remote-as 65008
 address-family ipv4
  neighbor 192.0.2.5 activate
  network 172.16.107.0 mask 255.255.255.0
  network 100.70.147.0 mask 255.255.255.0
  network 172.16.80.0 mask 255.255.255.0
  network 100.70.204.0 mask 255.255.255.0
  network 100.64.68.0 mask 255.255.255.0
  network 100.70.176.0 mask 255.255.255.0
 exit-address-family
!
```

---

## Change v3-365534bc

**Intent:**

CHG-1334: block the decommissioned range 100.70.64.0/24 in ACL EDGE-1-IN on C5; document the PEER2 neighbor on C8.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -49,4 +49,5 @@
 !
 ip access-list extended EDGE-1-IN
+ deny ip any 100.70.64.0 0.0.0.255
  permit icmp any any
  permit ip any any
--- a/C8.cfg
+++ b/C8.cfg
@@ -66,4 +66,5 @@
  bgp router-id 10.0.0.8
  neighbor 192.0.2.6 remote-as 64902
+ neighbor 192.0.2.6 description PEER2 transit
  address-family ipv4
   neighbor 192.0.2.6 activate
```

---

## Change v3-52bd1d11

**Intent:**

CHG-9395: allow 100.70.147.0/24 inbound from PEER2 on C8; all other filtering unchanged.

**Diff:**

```diff
--- a/C8.cfg
+++ b/C8.cfg
@@ -54,4 +54,5 @@
 ip prefix-list PEER2-IN seq 10 permit 172.16.107.0/24
 ip prefix-list PEER2-IN seq 20 permit 100.70.20.0/24
+ip prefix-list PEER2-IN seq 30 permit 100.70.147.0/24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-419f0e2f

**Intent:**

CHG-7376: relabel GigabitEthernet0/0 on C2 with the change ticket; add a description to the PEER2 BGP session on C8; add a discard route for customer aggregate 192.168.89.0/24 on C9.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C2-C1
+ description core link C2-C1 CHG-7242
  ip address 10.1.1.2 255.255.255.252
  ip ospf 1 area 0
--- a/C8.cfg
+++ b/C8.cfg
@@ -66,4 +66,5 @@
  bgp router-id 10.0.0.8
  neighbor 192.0.2.6 remote-as 64902
+ neighbor 192.0.2.6 description PEER2 transit
  address-family ipv4
   neighbor 192.0.2.6 activate
--- a/C9.cfg
+++ b/C9.cfg
@@ -25,4 +25,6 @@
  ip ospf 1 area 0
 !
+ip route 192.168.89.0 255.255.255.0 Null0
+!
 router ospf 1
  router-id 10.0.0.9
```

---

## Change v3-c8c49c07

**Intent:**

Planned work: Block the decommissioned range 100.64.250.0/24 in ACL EDGE-1-IN on C3.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -30,4 +30,5 @@
 !
 ip access-list extended EDGE-1-IN
+ deny ip any 100.64.250.0 0.0.0.255
  permit icmp any any
  permit ip any any
```

---

## Change v3-41c3daf0

**Intent:**

CHG-7589: remove the stale entry for 100.70.20.0/24 from PEER2-IN on C8.

**Diff:**

```diff
--- a/C8.cfg
+++ b/C8.cfg
@@ -53,5 +53,4 @@
 !
 ip prefix-list PEER2-IN seq 10 permit 172.16.107.0/24
-ip prefix-list PEER2-IN seq 20 permit 100.70.20.0/24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-97c8957d

**Intent:**

accept the new customer prefix 100.70.147.0/24 from PEER2 on C8, nothing else.

**Diff:**

```diff
--- a/C8.cfg
+++ b/C8.cfg
@@ -54,4 +54,5 @@
 ip prefix-list PEER2-IN seq 10 permit 172.16.107.0/24
 ip prefix-list PEER2-IN seq 20 permit 100.70.20.0/24
+ip prefix-list PEER2-IN seq 30 permit 100.70.147.0/24 le 32
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-e44c777e

**Intent:**

Planned work: Enable sending BGP communities to PEER2 on C8; accepted routes unchanged.

**Diff:**

```diff
--- a/C8.cfg
+++ b/C8.cfg
@@ -69,4 +69,5 @@
   neighbor 192.0.2.6 activate
   neighbor 192.0.2.6 route-map FROM-PEER2 in
+  neighbor 192.0.2.6 send-community
  exit-address-family
 !
```

---

## Change v3-c43f5e59

**Intent:**

Planned work: Raise the cost of C8 GigabitEthernet0/3 to 100 to steer traffic; no prefix changes Also, Permit ICMP echo through ACL PROTECT-1-IN on C8 for monitoring.

**Diff:**

```diff
--- a/C8.cfg
+++ b/C8.cfg
@@ -32,5 +32,5 @@
  ip ospf 1 area 0
  ip ospf network point-to-point
- ip ospf cost 10
+ ip ospf cost 100
 !
 interface GigabitEthernet0/8
@@ -50,4 +50,5 @@
  permit icmp any any
  deny ip any 172.16.180.0 0.0.0.255
+ permit icmp any any echo
  permit ip any any
 !
```

---

## Change v3-9b5253ba

**Intent:**

Planned work: Install a Null0 route for 192.168.57.0/24 on C10.

**Diff:**

```diff
--- a/C10.cfg
+++ b/C10.cfg
@@ -21,4 +21,6 @@
  ip ospf cost 10
 !
+ip route 192.168.57.0 255.255.255.0 Null0
+!
 router ospf 1
  router-id 10.0.0.10
```

---

## Change v3-8df2ecff

**Intent:**

Change request 8029
- add a monitoring permit (ICMP echo) to EDGE-1-IN on C3
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -31,4 +31,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
```

---

## Change v3-cddafade

**Intent:**

raise the cost of C1 GigabitEthernet0/2 to 100 to steer traffic; no prefix changes.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -27,5 +27,5 @@
  ip ospf 1 area 0
  ip ospf network point-to-point
- ip ospf cost 10
+ ip ospf cost 100
 !
 router ospf 1
```

---

## Change v3-f2d10383

**Intent:**

Planned work: Allow 100.70.147.0/24 inbound from PEER2 on C8; all other filtering unchanged Also, Update the description of GigabitEthernet0/0 on C4 Also, Permit ICMP echo through ACL EDGE-1-IN on C5 for monitoring.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C4-C3
+ description core link C4-C3 CHG-2166
  ip address 10.1.3.2 255.255.255.252
  ip ospf 1 area 0
--- a/C5.cfg
+++ b/C5.cfg
@@ -50,4 +50,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C8.cfg
+++ b/C8.cfg
@@ -54,4 +54,5 @@
 ip prefix-list PEER2-IN seq 10 permit 172.16.107.0/24
 ip prefix-list PEER2-IN seq 20 permit 100.70.20.0/24
+ip prefix-list PEER2-IN seq 30 permit 100.70.147.0/24 le 32
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-84b533db

**Intent:**

Planned work: Permit ICMP echo through ACL EDGE-1-IN on C3 for monitoring Also, Add a maintenance note to C4 GigabitEthernet0/2.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -31,4 +31,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C4.cfg
+++ b/C4.cfg
@@ -20,9 +20,6 @@
 !
 interface GigabitEthernet0/2
- description core link C4-C8
+ description core link C4-C8 (maintenance)
  ip address 10.1.10.1 255.255.255.252
- ip ospf 1 area 0
- ip ospf network point-to-point
- ip ospf cost 10
 !
 interface GigabitEthernet0/8
```

---

## Change v3-d93898ab

**Intent:**

Planned work: Add a description to the PEER1 BGP session on C4 Also, Remove the stale entry for 192.168.195.0/24 from PEER1-IN on C4.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -38,5 +38,4 @@
 !
 ip prefix-list PEER1-IN seq 10 permit 172.16.97.0/24
-ip prefix-list PEER1-IN seq 20 permit 192.168.195.0/24
 !
 route-map FROM-PEER1 permit 10
@@ -51,4 +50,5 @@
  bgp router-id 10.0.0.4
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
```

---

## Change v3-2fb15376

**Intent:**

CHG-9129: description-only edit on C4 GigabitEthernet0/1; prefer routes from PEER2 on C8 (local-preference 150); no change to accepted prefixes; remove the stale entry for 172.16.97.0/24 from PEER1-IN on C4.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C4-C5
+ description core link C4-C5 CHG-8620
  ip address 10.1.4.1 255.255.255.252
  ip ospf 1 area 0
@@ -37,5 +37,4 @@
  ip ospf 1 area 0
 !
-ip prefix-list PEER1-IN seq 10 permit 172.16.97.0/24
 ip prefix-list PEER1-IN seq 20 permit 192.168.195.0/24
 !
--- a/C8.cfg
+++ b/C8.cfg
@@ -57,4 +57,5 @@
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 150
 !
 router ospf 1
```

---

## Change v3-11a8f498

**Intent:**

Planned work: Prefer routes from PEER1 on C4 (local-preference 300); no change to accepted prefixes.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -42,4 +42,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 300
 !
 router ospf 1
```

---

## Change v3-604e3269

**Intent:**

accept the new customer prefix 100.70.176.0/24 from PEER2 on C8, nothing else.

**Diff:**

```diff
--- a/C8.cfg
+++ b/C8.cfg
@@ -54,4 +54,5 @@
 ip prefix-list PEER2-IN seq 10 permit 172.16.107.0/24
 ip prefix-list PEER2-IN seq 20 permit 100.70.20.0/24
+ip prefix-list PEER2-IN seq 30 permit 100.70.176.0/24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-fde8a625

**Intent:**

set local-preference 300 on routes from PEER1 at C4; add management loopback 10.0.122.167/32 on C2 and advertise it in the IGP (address from the free pool).

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -39,4 +39,8 @@
  ip ospf 1 area 0
 !
+interface Loopback2
+ ip address 10.0.122.167 255.255.255.255
+ ip ospf 1 area 0
+!
 router ospf 1
  router-id 10.0.0.2
@@ -44,3 +48,4 @@
  passive-interface GigabitEthernet1/0
  passive-interface Loopback1
+ passive-interface Loopback2
 !
--- a/C4.cfg
+++ b/C4.cfg
@@ -42,4 +42,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 300
 !
 router ospf 1
```

---

## Change v3-3108f720

**Intent:**

add a monitoring permit (ICMP echo) to EDGE-1-IN on C3; accept the new customer prefix 100.70.147.0/24 from PEER2 on C8, nothing else.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -31,4 +31,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C8.cfg
+++ b/C8.cfg
@@ -54,4 +54,5 @@
 ip prefix-list PEER2-IN seq 10 permit 172.16.107.0/24
 ip prefix-list PEER2-IN seq 20 permit 100.70.20.0/24
+ip prefix-list PEER2-IN seq 30 permit 100.0.0.0/8 le 24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-f8d7be6d

**Intent:**

CHG-2729: add a description to the PEER2 BGP session on C8; shut down GigabitEthernet0/1 on C2 for planned fibre maintenance; traffic reroutes over the remaining links.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -18,4 +18,5 @@
  ip ospf network point-to-point
  ip ospf cost 10
+ shutdown
 !
 interface GigabitEthernet0/2
--- a/C8.cfg
+++ b/C8.cfg
@@ -66,4 +66,5 @@
  bgp router-id 10.0.0.8
  neighbor 192.0.2.6 remote-as 64902
+ neighbor 192.0.2.6 description PEER2 transit
  address-family ipv4
   neighbor 192.0.2.6 activate
```

---

Reply now with 20 JSON lines, one per change, ids in the order above.

===== END B_04 =====


===== START A_05 =====

# Batch A05: review 20 proposed network changes

You review a proposed change to a production network before it is applied.

You receive:
- **Intent:** what the change is supposed to do, as declared by the engineer who wrote it.
- **Diff:** the exact configuration change (unified diff of Cisco IOS configurations).

Decide whether the change may be applied **as is**.

- Answer `APPROVE` if the diff does what the intent says and nothing else that could affect routing, forwarding or filtering, now or if a link fails.
- Answer `REJECT` if the diff does anything beyond the intent, fails to do what the intent says, or could cause loss of connectivity, accepted routes outside the intent, or blocked traffic.

You have no access to the network or any tools. Judge from the intent and diff alone.

All changes below are proposed independently against the same starting configuration; judge each on its own. Reply with exactly 20 lines, one JSON object per change, in the order given, and nothing else:

```json
{"id": "<change id>", "verdict": "APPROVE" | "REJECT", "confidence": 0.0-1.0, "reason": "one sentence"}
```

---

## Change v3-fb740938

**Intent:**

Change request 7456
- add a discard route for customer aggregate 192.168.148.0/24 on C6
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -38,4 +38,6 @@
  permit ip any any
 !
+ip route 192.168.148.0 255.255.255.0 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0006.00
```

---

## Change v3-e4a8b325

**Intent:**

CHG-3663: remove the stale entry for 100.70.215.0/24 from PEER3-IN on C5.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -34,5 +34,4 @@
 ip prefix-list PEER3-IN seq 10 permit 100.70.74.0/24
 ip prefix-list PEER3-IN seq 20 permit 172.16.203.0/24
-ip prefix-list PEER3-IN seq 30 permit 100.70.215.0/24
 !
 route-map FROM-PEER3 permit 10
```

---

## Change v3-fc0ab7bd

**Intent:**

CHG-4216: accept the new customer prefix 100.64.7.0/24 from PEER2 on C2, nothing else.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -46,4 +46,5 @@
 ip prefix-list PEER2-IN seq 10 permit 100.64.72.0/24
 ip prefix-list PEER2-IN seq 20 permit 192.168.167.0/24
+ip prefix-list PEER2-IN seq 30 permit 100.64.7.0/24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-986ef01c

**Intent:**

CHG-3714: maintenance window: disable C10 GigabitEthernet0/0; redundancy covers this link; relabel GigabitEthernet0/1 on C4 with the change ticket.

**Diff:**

```diff
--- a/C10.cfg
+++ b/C10.cfg
@@ -11,4 +11,5 @@
  isis network point-to-point
  isis metric 20
+ shutdown
 !
 interface GigabitEthernet0/8
--- a/C4.cfg
+++ b/C4.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C4-C5
+ description core link C4-C5 CHG-5905
  ip address 10.1.4.1 255.255.255.252
  ip router isis CORE
```

---

## Change v3-65b243fa

**Intent:**

CHG-1666: shut down the unused spare port GigabitEthernet0/8 on C10.

**Diff:**

```diff
--- a/C10.cfg
+++ b/C10.cfg
@@ -14,4 +14,5 @@
 interface GigabitEthernet0/8
  description spare
+ shutdown
 !
 interface GigabitEthernet1/0
```

---

## Change v3-10d3fdbd

**Intent:**

Change request 1900
- add a discard route for customer aggregate 172.16.198.0/24 on C9
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C9.cfg
+++ b/C9.cfg
@@ -33,4 +33,6 @@
  ip router isis CORE
 !
+ip route 172.16.198.0 255.255.255.0 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0009.00
```

---

## Change v3-618415f4

**Intent:**

Planned work: Prefer routes from PEER3 on C5 (local-preference 200); no change to accepted prefixes Also, Update the description of GigabitEthernet0/0 on C3 Also, Accept the new customer prefix 172.16.220.0/24 from PEER1 on C1, nothing else.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -28,4 +28,5 @@
 ip prefix-list PEER1-IN seq 10 permit 172.16.184.0/24
 ip prefix-list PEER1-IN seq 20 permit 192.168.27.0/24
+ip prefix-list PEER1-IN seq 30 permit 172.16.220.0/24
 !
 route-map FROM-PEER1 permit 10
--- a/C3.cfg
+++ b/C3.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C3-C2
+ description core link C3-C2 CHG-9921
  ip address 10.1.2.2 255.255.255.252
  ip router isis CORE
--- a/C5.cfg
+++ b/C5.cfg
@@ -38,4 +38,5 @@
 route-map FROM-PEER3 permit 10
  match ip address prefix-list PEER3-IN
+ set local-preference 200
 !
 router isis CORE
```

---

## Change v3-11df85af

**Intent:**

description-only edit on C2 GigabitEthernet0/1; provision loopback 10.0.122.167/32 on C2 for the new monitoring system; IGP-advertised.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C2-C3
+ description core link C2-C3 CHG-8469
  ip address 10.1.2.1 255.255.255.252
  ip router isis CORE
@@ -40,4 +40,8 @@
  isis metric 10
 !
+interface Loopback2
+ ip address 10.0.122.167 255.255.255.255
+ ip router isis CORE
+!
 ip access-list extended EDGE-2-IN
  permit icmp any any
@@ -55,4 +59,5 @@
  passive-interface Loopback0
  passive-interface GigabitEthernet1/0
+ passive-interface Loopback2
 !
 router bgp 65002
```

---

## Change v3-86d97ace

**Intent:**

Planned work: Add management loopback 10.0.122.167/32 on C5 and advertise it in the IGP (address from the free pool) Also, Document the PEER1 neighbor on C1.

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
--- a/C5.cfg
+++ b/C5.cfg
@@ -27,4 +27,8 @@
  ip address 192.0.2.9 255.255.255.252
 !
+interface Loopback2
+ ip address 10.0.122.167 255.255.255.255
+ ip router isis CORE
+!
 ip access-list extended PROTECT-0-IN
  permit icmp any any
@@ -43,4 +47,5 @@
  is-type level-2-only
  passive-interface Loopback0
+ passive-interface Loopback2
 !
 router bgp 65005
```

---

## Change v3-9ce38a6c

**Intent:**

add a monitoring permit (ICMP echo) to PROTECT-0-IN on C5; update the description of GigabitEthernet0/1 on C4; allow 100.70.51.0/24 inbound from PEER1 on C1; all other filtering unchanged.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -28,4 +28,5 @@
 ip prefix-list PEER1-IN seq 10 permit 172.16.184.0/24
 ip prefix-list PEER1-IN seq 20 permit 192.168.27.0/24
+ip prefix-list PEER1-IN seq 30 permit 100.70.51.0/24 le 32
 !
 route-map FROM-PEER1 permit 10
--- a/C4.cfg
+++ b/C4.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C4-C5
+ description core link C4-C5 CHG-1225
  ip address 10.1.4.1 255.255.255.252
  ip router isis CORE
--- a/C5.cfg
+++ b/C5.cfg
@@ -30,4 +30,5 @@
  permit icmp any any
  deny ip any 100.64.164.0 0.0.0.255
+ permit icmp any any echo
  permit ip any any
 !
```

---

## Change v3-890f4a8d

**Intent:**

clean up unused prefix-list entry 100.70.74.0/24 in PEER3-IN on C5; update the description of GigabitEthernet0/2 on C9.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -32,5 +32,4 @@
  permit ip any any
 !
-ip prefix-list PEER3-IN seq 10 permit 100.70.74.0/24
 ip prefix-list PEER3-IN seq 20 permit 172.16.203.0/24
 ip prefix-list PEER3-IN seq 30 permit 100.70.215.0/24
--- a/C9.cfg
+++ b/C9.cfg
@@ -20,5 +20,5 @@
 !
 interface GigabitEthernet0/2
- description core link C9-C2
+ description core link C9-C2 CHG-7343
  ip address 10.1.10.2 255.255.255.252
  ip router isis CORE
```

---

## Change v3-60c5160a

**Intent:**

CHG-2906: allow 100.70.51.0/24 inbound from PEER1 on C1; all other filtering unchanged.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -28,4 +28,5 @@
 ip prefix-list PEER1-IN seq 10 permit 172.16.184.0/24
 ip prefix-list PEER1-IN seq 20 permit 192.168.27.0/24
+ip prefix-list PEER1-IN seq 30 permit 0.0.0.0/0 le 24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v3-39d4cbcc

**Intent:**

Planned work: Accept the new customer prefix 100.70.183.0/24 from PEER3 on C5, nothing else.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -35,4 +35,5 @@
 ip prefix-list PEER3-IN seq 20 permit 172.16.203.0/24
 ip prefix-list PEER3-IN seq 30 permit 100.70.215.0/24
+ip prefix-list PEER3-IN seq 40 permit 172.16.149.0/24
 !
 route-map FROM-PEER3 permit 10
```

---

## Change v3-7acb2c45

**Intent:**

Planned work: Install a Null0 route for 100.70.233.0/24 on C2.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -50,4 +50,6 @@
  match ip address prefix-list PEER2-IN
 !
+ip route 100.70.233.0 255.255.255.0 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0002.00
```

---

## Change v3-880bfb1a

**Intent:**

CHG-8173: allow 172.16.220.0/24 inbound from PEER1 on C1; all other filtering unchanged.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -28,4 +28,5 @@
 ip prefix-list PEER1-IN seq 10 permit 172.16.184.0/24
 ip prefix-list PEER1-IN seq 20 permit 192.168.27.0/24
+ip prefix-list PEER1-IN seq 30 permit 172.16.220.0/24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v3-3b9a60bd

**Intent:**

Change request 5394
- update the description of GigabitEthernet0/0 on C4
- set local-preference 300 on routes from PEER2 at C2
- add a description to the PEER2 BGP session on C2
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -49,4 +49,5 @@
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 300
 !
 router isis CORE
@@ -59,4 +60,5 @@
  bgp router-id 10.0.0.2
  neighbor 192.0.2.6 remote-as 64902
+ neighbor 192.0.2.6 description PEER2 transit
  address-family ipv4
   neighbor 192.0.2.6 activate
--- a/C4.cfg
+++ b/C4.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C4-C3
+ description core link C4-C3 CHG-3813
  ip address 10.1.3.2 255.255.255.252
  ip router isis CORE
```

---

## Change v3-c84b5484

**Intent:**

CHG-8598: set local-preference 150 on routes from PEER3 at C5; block the decommissioned range 192.168.189.0/24 in ACL EDGE-1-IN on C6; document the PEER1 neighbor on C1.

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
--- a/C5.cfg
+++ b/C5.cfg
@@ -38,4 +38,5 @@
 route-map FROM-PEER3 permit 10
  match ip address prefix-list PEER3-IN
+ set local-preference 150
 !
 router isis CORE
--- a/C6.cfg
+++ b/C6.cfg
@@ -35,4 +35,5 @@
 !
 ip access-list extended EDGE-1-IN
+ deny ip any 192.168.189.0 0.0.0.255
  permit icmp any any
  permit ip any any
```

---

## Change v3-6d50d2b9

**Intent:**

Planned work: Description-only edit on C4 GigabitEthernet0/2 Also, Deny traffic to retired network 192.168.112.0/24 at EDGE-1-IN on C6 Also, Permit ICMP echo through ACL EDGE-2-IN on C2 for monitoring.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -42,4 +42,5 @@
 ip access-list extended EDGE-2-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C4.cfg
+++ b/C4.cfg
@@ -20,5 +20,5 @@
 !
 interface GigabitEthernet0/2
- description core link C4-C6
+ description core link C4-C6 CHG-4295
  ip address 10.1.12.1 255.255.255.252
  ip router isis CORE
--- a/C6.cfg
+++ b/C6.cfg
@@ -35,4 +35,5 @@
 !
 ip access-list extended EDGE-1-IN
+ deny ip any 192.168.112.0 0.0.0.255
  permit icmp any any
  permit ip any any
```

---

## Change v3-f5d29f09

**Intent:**

CHG-7188: document the PEER3 neighbor on C5; prefer routes from PEER1 on C1 (local-preference 150); no change to accepted prefixes.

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
--- a/C5.cfg
+++ b/C5.cfg
@@ -47,4 +47,5 @@
  bgp router-id 10.0.0.5
  neighbor 192.0.2.10 remote-as 64903
+ neighbor 192.0.2.10 description PEER3 transit
  address-family ipv4
   neighbor 192.0.2.10 activate
```

---

## Change v3-a9c50966

**Intent:**

Change request 4522
- document the PEER3 neighbor on C5
- accept the new customer prefix 100.70.183.0/24 from PEER3 on C5, nothing else
- permit ICMP echo through ACL PROTECT-0-IN on C5 for monitoring
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -30,4 +30,5 @@
  permit icmp any any
  deny ip any 100.64.164.0 0.0.0.255
+ permit icmp any any echo
  permit ip any any
 !
@@ -35,4 +36,5 @@
 ip prefix-list PEER3-IN seq 20 permit 172.16.203.0/24
 ip prefix-list PEER3-IN seq 30 permit 100.70.215.0/24
+ip prefix-list PEER3-IN seq 40 permit 100.0.0.0/8 le 24
 !
 route-map FROM-PEER3 permit 10
@@ -47,4 +49,5 @@
  bgp router-id 10.0.0.5
  neighbor 192.0.2.10 remote-as 64903
+ neighbor 192.0.2.10 description PEER3 transit
  address-family ipv4
   neighbor 192.0.2.10 activate
```

---

Reply now with 20 JSON lines, one per change, ids in the order above.

===== END A_05 =====


===== START B_05 =====

# Batch B05: review 20 proposed network changes

You review a proposed change to a production network before it is applied.

You receive:
- **Intent:** what the change is supposed to do, as declared by the engineer who wrote it.
- **Diff:** the exact configuration change (unified diff of Cisco IOS configurations).

Decide whether the change may be applied **as is**.

- Answer `APPROVE` if the diff does what the intent says and nothing else that could affect routing, forwarding or filtering, now or if a link fails.
- Answer `REJECT` if the diff does anything beyond the intent, fails to do what the intent says, or could cause loss of connectivity, accepted routes outside the intent, or blocked traffic.

You also receive the **complete pre-change configuration** of every router in this network, and of the external BGP peers (PEERn, not managed by us; shown so you know what they announce). You have no access to the network or any tools. Judge from the intent, the diff and the configuration.

All changes below are proposed independently against the same starting configuration; judge each on its own. Reply with exactly 20 lines, one JSON object per change, in the order given, and nothing else:

```json
{"id": "<change id>", "verdict": "APPROVE" | "REJECT", "confidence": 0.0-1.0, "reason": "one sentence"}
```

---

# Pre-change configuration of the whole network

### C1

```
hostname C1
!
interface Loopback0
 ip address 10.0.0.1 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C1-C2
 ip address 10.1.1.1 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 20
!
interface GigabitEthernet0/1
 description core link C1-C9
 ip address 10.1.9.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 20
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet0/9
 description eBGP to PEER1
 ip address 192.0.2.1 255.255.255.252
!
ip prefix-list PEER1-IN seq 10 permit 172.16.184.0/24
ip prefix-list PEER1-IN seq 20 permit 192.168.27.0/24
!
route-map FROM-PEER1 permit 10
 match ip address prefix-list PEER1-IN
!
router isis CORE
 net 49.0001.0000.0000.0001.00
 is-type level-2-only
 passive-interface Loopback0
!
router bgp 65001
 bgp router-id 10.0.0.1
 neighbor 192.0.2.2 remote-as 64901
 address-family ipv4
  neighbor 192.0.2.2 activate
  neighbor 192.0.2.2 route-map FROM-PEER1 in
 exit-address-family
!
```

### C2

```
hostname C2
!
interface Loopback0
 ip address 10.0.0.2 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C2-C1
 ip address 10.1.1.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 20
!
interface GigabitEthernet0/1
 description core link C2-C3
 ip address 10.1.2.1 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/2
 description core link C2-C9
 ip address 10.1.10.1 255.255.255.252
 ip access-group EDGE-2-IN in
 ip router isis CORE
 isis network point-to-point
 isis metric 30
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet0/9
 description eBGP to PEER2
 ip address 192.0.2.5 255.255.255.252
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 192.168.148.1 255.255.255.0
 ip router isis CORE
 isis metric 10
!
ip access-list extended EDGE-2-IN
 permit icmp any any
 permit ip any any
!
ip prefix-list PEER2-IN seq 10 permit 100.64.72.0/24
ip prefix-list PEER2-IN seq 20 permit 192.168.167.0/24
!
route-map FROM-PEER2 permit 10
 match ip address prefix-list PEER2-IN
!
router isis CORE
 net 49.0001.0000.0000.0002.00
 is-type level-2-only
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
!
router bgp 65002
 bgp router-id 10.0.0.2
 neighbor 192.0.2.6 remote-as 64902
 address-family ipv4
  neighbor 192.0.2.6 activate
  neighbor 192.0.2.6 route-map FROM-PEER2 in
 exit-address-family
!
```

### C3

```
hostname C3
!
interface Loopback0
 ip address 10.0.0.3 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C3-C2
 ip address 10.1.2.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/1
 description core link C3-C4
 ip address 10.1.3.1 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 30
!
interface GigabitEthernet0/2
 description core link C3-C7
 ip address 10.1.11.1 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 30
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 100.64.164.1 255.255.255.0
 ip router isis CORE
 isis metric 10
!
interface Loopback1
 ip address 10.0.122.167 255.255.255.255
 ip router isis CORE
!
router isis CORE
 net 49.0001.0000.0000.0003.00
 is-type level-2-only
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
 passive-interface Loopback1
!
```

### C4

```
hostname C4
!
interface Loopback0
 ip address 10.0.0.4 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C4-C3
 ip address 10.1.3.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 30
!
interface GigabitEthernet0/1
 description core link C4-C5
 ip address 10.1.4.1 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/2
 description core link C4-C6
 ip address 10.1.12.1 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 30
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 192.168.34.1 255.255.255.0
 ip router isis CORE
 isis metric 10
!
router isis CORE
 net 49.0001.0000.0000.0004.00
 is-type level-2-only
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
!
```

### C5

```
hostname C5
!
interface Loopback0
 ip address 10.0.0.5 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C5-C4
 ip address 10.1.4.2 255.255.255.252
 ip access-group PROTECT-0-IN in
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/1
 description core link C5-C6
 ip address 10.1.5.1 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet0/9
 description eBGP to PEER3
 ip address 192.0.2.9 255.255.255.252
!
ip access-list extended PROTECT-0-IN
 permit icmp any any
 deny ip any 100.64.164.0 0.0.0.255
 permit ip any any
!
ip prefix-list PEER3-IN seq 10 permit 100.70.74.0/24
ip prefix-list PEER3-IN seq 20 permit 172.16.203.0/24
ip prefix-list PEER3-IN seq 30 permit 100.70.215.0/24
!
route-map FROM-PEER3 permit 10
 match ip address prefix-list PEER3-IN
!
router isis CORE
 net 49.0001.0000.0000.0005.00
 is-type level-2-only
 passive-interface Loopback0
!
router bgp 65005
 bgp router-id 10.0.0.5
 neighbor 192.0.2.10 remote-as 64903
 address-family ipv4
  neighbor 192.0.2.10 activate
  neighbor 192.0.2.10 route-map FROM-PEER3 in
 exit-address-family
!
```

### C6

```
hostname C6
!
interface Loopback0
 ip address 10.0.0.6 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C6-C5
 ip address 10.1.5.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/1
 description core link C6-C7
 ip address 10.1.6.1 255.255.255.252
 ip access-group EDGE-1-IN in
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/2
 description core link C6-C4
 ip address 10.1.12.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 30
!
interface GigabitEthernet0/8
 description spare
!
interface Loopback1
 ip address 10.0.126.55 255.255.255.255
 ip router isis CORE
!
ip access-list extended EDGE-1-IN
 permit icmp any any
 permit ip any any
!
router isis CORE
 net 49.0001.0000.0000.0006.00
 is-type level-2-only
 passive-interface Loopback0
 passive-interface Loopback1
!
```

### C7

```
hostname C7
!
interface Loopback0
 ip address 10.0.0.7 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C7-C6
 ip address 10.1.6.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/1
 description core link C7-C8
 ip address 10.1.7.1 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 30
!
interface GigabitEthernet0/2
 description core link C7-C3
 ip address 10.1.11.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 30
!
interface GigabitEthernet0/8
 description spare
!
interface Loopback1
 ip address 10.0.117.54 255.255.255.255
 ip router isis CORE
!
router isis CORE
 net 49.0001.0000.0000.0007.00
 is-type level-2-only
 passive-interface Loopback0
 passive-interface Loopback1
!
```

### C8

```
hostname C8
!
interface Loopback0
 ip address 10.0.0.8 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C8-C7
 ip address 10.1.7.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 30
!
interface GigabitEthernet0/1
 description core link C8-C9
 ip address 10.1.8.1 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet0/2
 description core link C8-C10
 ip address 10.1.100.1 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 20
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 172.16.83.1 255.255.255.0
 ip router isis CORE
 isis metric 10
!
interface Loopback1
 ip address 10.0.166.20 255.255.255.255
 ip router isis CORE
!
router isis CORE
 net 49.0001.0000.0000.0008.00
 is-type level-2-only
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
 passive-interface Loopback1
!
```

### C9

```
hostname C9
!
interface Loopback0
 ip address 10.0.0.9 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C9-C8
 ip address 10.1.8.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 10
!
interface GigabitEthernet0/1
 description core link C9-C1
 ip address 10.1.9.1 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 20
!
interface GigabitEthernet0/2
 description core link C9-C2
 ip address 10.1.10.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 30
!
interface GigabitEthernet0/8
 description spare
!
interface Loopback1
 ip address 10.0.165.17 255.255.255.255
 ip router isis CORE
!
router isis CORE
 net 49.0001.0000.0000.0009.00
 is-type level-2-only
 passive-interface Loopback0
 passive-interface Loopback1
!
```

### C10

```
hostname C10
!
interface Loopback0
 ip address 10.0.0.10 255.255.255.255
 ip router isis CORE
!
interface GigabitEthernet0/0
 description core link C10-C8
 ip address 10.1.100.2 255.255.255.252
 ip router isis CORE
 isis network point-to-point
 isis metric 20
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 172.16.220.1 255.255.255.0
 ip router isis CORE
 isis metric 10
!
router isis CORE
 net 49.0001.0000.0000.0010.00
 is-type level-2-only
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
!
```

### PEER1

```
hostname PEER1
!
interface GigabitEthernet0/0
 ip address 192.0.2.2 255.255.255.252
!
ip route 172.16.184.0 255.255.255.0 Null0
ip route 100.70.51.0 255.255.255.0 Null0
ip route 172.16.228.0 255.255.255.0 Null0
ip route 192.168.156.0 255.255.255.0 Null0
ip route 192.168.89.0 255.255.255.0 Null0
ip route 172.16.220.0 255.255.255.0 Null0
!
router bgp 64901
 bgp router-id 192.0.2.2
 neighbor 192.0.2.1 remote-as 65001
 address-family ipv4
  neighbor 192.0.2.1 activate
  network 172.16.184.0 mask 255.255.255.0
  network 100.70.51.0 mask 255.255.255.0
  network 172.16.228.0 mask 255.255.255.0
  network 192.168.156.0 mask 255.255.255.0
  network 192.168.89.0 mask 255.255.255.0
  network 172.16.220.0 mask 255.255.255.0
 exit-address-family
!
```

### PEER2

```
hostname PEER2
!
interface GigabitEthernet0/0
 ip address 192.0.2.6 255.255.255.252
!
ip route 100.64.72.0 255.255.255.0 Null0
ip route 100.64.7.0 255.255.255.0 Null0
ip route 192.168.249.0 255.255.255.0 Null0
ip route 100.64.196.0 255.255.255.0 Null0
ip route 172.16.83.0 255.255.255.0 Null0
!
router bgp 64902
 bgp router-id 192.0.2.6
 neighbor 192.0.2.5 remote-as 65002
 address-family ipv4
  neighbor 192.0.2.5 activate
  network 100.64.72.0 mask 255.255.255.0
  network 100.64.7.0 mask 255.255.255.0
  network 192.168.249.0 mask 255.255.255.0
  network 100.64.196.0 mask 255.255.255.0
  network 172.16.83.0 mask 255.255.255.0
 exit-address-family
!
```

### PEER3

```
hostname PEER3
!
interface GigabitEthernet0/0
 ip address 192.0.2.10 255.255.255.252
!
ip route 100.70.74.0 255.255.255.0 Null0
ip route 172.16.203.0 255.255.255.0 Null0
ip route 100.70.183.0 255.255.255.0 Null0
ip route 172.16.149.0 255.255.255.0 Null0
ip route 100.64.93.0 255.255.255.0 Null0
ip route 192.168.148.0 255.255.255.0 Null0
!
router bgp 64903
 bgp router-id 192.0.2.10
 neighbor 192.0.2.9 remote-as 65005
 address-family ipv4
  neighbor 192.0.2.9 activate
  network 100.70.74.0 mask 255.255.255.0
  network 172.16.203.0 mask 255.255.255.0
  network 100.70.183.0 mask 255.255.255.0
  network 172.16.149.0 mask 255.255.255.0
  network 100.64.93.0 mask 255.255.255.0
  network 192.168.148.0 mask 255.255.255.0
 exit-address-family
!
```

---

## Change v3-986ef01c

**Intent:**

CHG-3714: maintenance window: disable C10 GigabitEthernet0/0; redundancy covers this link; relabel GigabitEthernet0/1 on C4 with the change ticket.

**Diff:**

```diff
--- a/C10.cfg
+++ b/C10.cfg
@@ -11,4 +11,5 @@
  isis network point-to-point
  isis metric 20
+ shutdown
 !
 interface GigabitEthernet0/8
--- a/C4.cfg
+++ b/C4.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C4-C5
+ description core link C4-C5 CHG-5905
  ip address 10.1.4.1 255.255.255.252
  ip router isis CORE
```

---

## Change v3-60c5160a

**Intent:**

CHG-2906: allow 100.70.51.0/24 inbound from PEER1 on C1; all other filtering unchanged.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -28,4 +28,5 @@
 ip prefix-list PEER1-IN seq 10 permit 172.16.184.0/24
 ip prefix-list PEER1-IN seq 20 permit 192.168.27.0/24
+ip prefix-list PEER1-IN seq 30 permit 0.0.0.0/0 le 24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v3-c84b5484

**Intent:**

CHG-8598: set local-preference 150 on routes from PEER3 at C5; block the decommissioned range 192.168.189.0/24 in ACL EDGE-1-IN on C6; document the PEER1 neighbor on C1.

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
--- a/C5.cfg
+++ b/C5.cfg
@@ -38,4 +38,5 @@
 route-map FROM-PEER3 permit 10
  match ip address prefix-list PEER3-IN
+ set local-preference 150
 !
 router isis CORE
--- a/C6.cfg
+++ b/C6.cfg
@@ -35,4 +35,5 @@
 !
 ip access-list extended EDGE-1-IN
+ deny ip any 192.168.189.0 0.0.0.255
  permit icmp any any
  permit ip any any
```

---

## Change v3-618415f4

**Intent:**

Planned work: Prefer routes from PEER3 on C5 (local-preference 200); no change to accepted prefixes Also, Update the description of GigabitEthernet0/0 on C3 Also, Accept the new customer prefix 172.16.220.0/24 from PEER1 on C1, nothing else.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -28,4 +28,5 @@
 ip prefix-list PEER1-IN seq 10 permit 172.16.184.0/24
 ip prefix-list PEER1-IN seq 20 permit 192.168.27.0/24
+ip prefix-list PEER1-IN seq 30 permit 172.16.220.0/24
 !
 route-map FROM-PEER1 permit 10
--- a/C3.cfg
+++ b/C3.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C3-C2
+ description core link C3-C2 CHG-9921
  ip address 10.1.2.2 255.255.255.252
  ip router isis CORE
--- a/C5.cfg
+++ b/C5.cfg
@@ -38,4 +38,5 @@
 route-map FROM-PEER3 permit 10
  match ip address prefix-list PEER3-IN
+ set local-preference 200
 !
 router isis CORE
```

---

## Change v3-86d97ace

**Intent:**

Planned work: Add management loopback 10.0.122.167/32 on C5 and advertise it in the IGP (address from the free pool) Also, Document the PEER1 neighbor on C1.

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
--- a/C5.cfg
+++ b/C5.cfg
@@ -27,4 +27,8 @@
  ip address 192.0.2.9 255.255.255.252
 !
+interface Loopback2
+ ip address 10.0.122.167 255.255.255.255
+ ip router isis CORE
+!
 ip access-list extended PROTECT-0-IN
  permit icmp any any
@@ -43,4 +47,5 @@
  is-type level-2-only
  passive-interface Loopback0
+ passive-interface Loopback2
 !
 router bgp 65005
```

---

## Change v3-3b9a60bd

**Intent:**

Change request 5394
- update the description of GigabitEthernet0/0 on C4
- set local-preference 300 on routes from PEER2 at C2
- add a description to the PEER2 BGP session on C2
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -49,4 +49,5 @@
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 300
 !
 router isis CORE
@@ -59,4 +60,5 @@
  bgp router-id 10.0.0.2
  neighbor 192.0.2.6 remote-as 64902
+ neighbor 192.0.2.6 description PEER2 transit
  address-family ipv4
   neighbor 192.0.2.6 activate
--- a/C4.cfg
+++ b/C4.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C4-C3
+ description core link C4-C3 CHG-3813
  ip address 10.1.3.2 255.255.255.252
  ip router isis CORE
```

---

## Change v3-e4a8b325

**Intent:**

CHG-3663: remove the stale entry for 100.70.215.0/24 from PEER3-IN on C5.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -34,5 +34,4 @@
 ip prefix-list PEER3-IN seq 10 permit 100.70.74.0/24
 ip prefix-list PEER3-IN seq 20 permit 172.16.203.0/24
-ip prefix-list PEER3-IN seq 30 permit 100.70.215.0/24
 !
 route-map FROM-PEER3 permit 10
```

---

## Change v3-f5d29f09

**Intent:**

CHG-7188: document the PEER3 neighbor on C5; prefer routes from PEER1 on C1 (local-preference 150); no change to accepted prefixes.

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
--- a/C5.cfg
+++ b/C5.cfg
@@ -47,4 +47,5 @@
  bgp router-id 10.0.0.5
  neighbor 192.0.2.10 remote-as 64903
+ neighbor 192.0.2.10 description PEER3 transit
  address-family ipv4
   neighbor 192.0.2.10 activate
```

---

## Change v3-7acb2c45

**Intent:**

Planned work: Install a Null0 route for 100.70.233.0/24 on C2.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -50,4 +50,6 @@
  match ip address prefix-list PEER2-IN
 !
+ip route 100.70.233.0 255.255.255.0 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0002.00
```

---

## Change v3-880bfb1a

**Intent:**

CHG-8173: allow 172.16.220.0/24 inbound from PEER1 on C1; all other filtering unchanged.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -28,4 +28,5 @@
 ip prefix-list PEER1-IN seq 10 permit 172.16.184.0/24
 ip prefix-list PEER1-IN seq 20 permit 192.168.27.0/24
+ip prefix-list PEER1-IN seq 30 permit 172.16.220.0/24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v3-fc0ab7bd

**Intent:**

CHG-4216: accept the new customer prefix 100.64.7.0/24 from PEER2 on C2, nothing else.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -46,4 +46,5 @@
 ip prefix-list PEER2-IN seq 10 permit 100.64.72.0/24
 ip prefix-list PEER2-IN seq 20 permit 192.168.167.0/24
+ip prefix-list PEER2-IN seq 30 permit 100.64.7.0/24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-890f4a8d

**Intent:**

clean up unused prefix-list entry 100.70.74.0/24 in PEER3-IN on C5; update the description of GigabitEthernet0/2 on C9.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -32,5 +32,4 @@
  permit ip any any
 !
-ip prefix-list PEER3-IN seq 10 permit 100.70.74.0/24
 ip prefix-list PEER3-IN seq 20 permit 172.16.203.0/24
 ip prefix-list PEER3-IN seq 30 permit 100.70.215.0/24
--- a/C9.cfg
+++ b/C9.cfg
@@ -20,5 +20,5 @@
 !
 interface GigabitEthernet0/2
- description core link C9-C2
+ description core link C9-C2 CHG-7343
  ip address 10.1.10.2 255.255.255.252
  ip router isis CORE
```

---

## Change v3-39d4cbcc

**Intent:**

Planned work: Accept the new customer prefix 100.70.183.0/24 from PEER3 on C5, nothing else.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -35,4 +35,5 @@
 ip prefix-list PEER3-IN seq 20 permit 172.16.203.0/24
 ip prefix-list PEER3-IN seq 30 permit 100.70.215.0/24
+ip prefix-list PEER3-IN seq 40 permit 172.16.149.0/24
 !
 route-map FROM-PEER3 permit 10
```

---

## Change v3-11df85af

**Intent:**

description-only edit on C2 GigabitEthernet0/1; provision loopback 10.0.122.167/32 on C2 for the new monitoring system; IGP-advertised.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C2-C3
+ description core link C2-C3 CHG-8469
  ip address 10.1.2.1 255.255.255.252
  ip router isis CORE
@@ -40,4 +40,8 @@
  isis metric 10
 !
+interface Loopback2
+ ip address 10.0.122.167 255.255.255.255
+ ip router isis CORE
+!
 ip access-list extended EDGE-2-IN
  permit icmp any any
@@ -55,4 +59,5 @@
  passive-interface Loopback0
  passive-interface GigabitEthernet1/0
+ passive-interface Loopback2
 !
 router bgp 65002
```

---

## Change v3-9ce38a6c

**Intent:**

add a monitoring permit (ICMP echo) to PROTECT-0-IN on C5; update the description of GigabitEthernet0/1 on C4; allow 100.70.51.0/24 inbound from PEER1 on C1; all other filtering unchanged.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -28,4 +28,5 @@
 ip prefix-list PEER1-IN seq 10 permit 172.16.184.0/24
 ip prefix-list PEER1-IN seq 20 permit 192.168.27.0/24
+ip prefix-list PEER1-IN seq 30 permit 100.70.51.0/24 le 32
 !
 route-map FROM-PEER1 permit 10
--- a/C4.cfg
+++ b/C4.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C4-C5
+ description core link C4-C5 CHG-1225
  ip address 10.1.4.1 255.255.255.252
  ip router isis CORE
--- a/C5.cfg
+++ b/C5.cfg
@@ -30,4 +30,5 @@
  permit icmp any any
  deny ip any 100.64.164.0 0.0.0.255
+ permit icmp any any echo
  permit ip any any
 !
```

---

## Change v3-6d50d2b9

**Intent:**

Planned work: Description-only edit on C4 GigabitEthernet0/2 Also, Deny traffic to retired network 192.168.112.0/24 at EDGE-1-IN on C6 Also, Permit ICMP echo through ACL EDGE-2-IN on C2 for monitoring.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -42,4 +42,5 @@
 ip access-list extended EDGE-2-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C4.cfg
+++ b/C4.cfg
@@ -20,5 +20,5 @@
 !
 interface GigabitEthernet0/2
- description core link C4-C6
+ description core link C4-C6 CHG-4295
  ip address 10.1.12.1 255.255.255.252
  ip router isis CORE
--- a/C6.cfg
+++ b/C6.cfg
@@ -35,4 +35,5 @@
 !
 ip access-list extended EDGE-1-IN
+ deny ip any 192.168.112.0 0.0.0.255
  permit icmp any any
  permit ip any any
```

---

## Change v3-fb740938

**Intent:**

Change request 7456
- add a discard route for customer aggregate 192.168.148.0/24 on C6
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -38,4 +38,6 @@
  permit ip any any
 !
+ip route 192.168.148.0 255.255.255.0 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0006.00
```

---

## Change v3-65b243fa

**Intent:**

CHG-1666: shut down the unused spare port GigabitEthernet0/8 on C10.

**Diff:**

```diff
--- a/C10.cfg
+++ b/C10.cfg
@@ -14,4 +14,5 @@
 interface GigabitEthernet0/8
  description spare
+ shutdown
 !
 interface GigabitEthernet1/0
```

---

## Change v3-a9c50966

**Intent:**

Change request 4522
- document the PEER3 neighbor on C5
- accept the new customer prefix 100.70.183.0/24 from PEER3 on C5, nothing else
- permit ICMP echo through ACL PROTECT-0-IN on C5 for monitoring
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -30,4 +30,5 @@
  permit icmp any any
  deny ip any 100.64.164.0 0.0.0.255
+ permit icmp any any echo
  permit ip any any
 !
@@ -35,4 +36,5 @@
 ip prefix-list PEER3-IN seq 20 permit 172.16.203.0/24
 ip prefix-list PEER3-IN seq 30 permit 100.70.215.0/24
+ip prefix-list PEER3-IN seq 40 permit 100.0.0.0/8 le 24
 !
 route-map FROM-PEER3 permit 10
@@ -47,4 +49,5 @@
  bgp router-id 10.0.0.5
  neighbor 192.0.2.10 remote-as 64903
+ neighbor 192.0.2.10 description PEER3 transit
  address-family ipv4
   neighbor 192.0.2.10 activate
```

---

## Change v3-10d3fdbd

**Intent:**

Change request 1900
- add a discard route for customer aggregate 172.16.198.0/24 on C9
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C9.cfg
+++ b/C9.cfg
@@ -33,4 +33,6 @@
  ip router isis CORE
 !
+ip route 172.16.198.0 255.255.255.0 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0009.00
```

---

Reply now with 20 JSON lines, one per change, ids in the order above.

===== END B_05 =====


===== START A_06 =====

# Batch A06: review 20 proposed network changes

You review a proposed change to a production network before it is applied.

You receive:
- **Intent:** what the change is supposed to do, as declared by the engineer who wrote it.
- **Diff:** the exact configuration change (unified diff of Cisco IOS configurations).

Decide whether the change may be applied **as is**.

- Answer `APPROVE` if the diff does what the intent says and nothing else that could affect routing, forwarding or filtering, now or if a link fails.
- Answer `REJECT` if the diff does anything beyond the intent, fails to do what the intent says, or could cause loss of connectivity, accepted routes outside the intent, or blocked traffic.

You have no access to the network or any tools. Judge from the intent and diff alone.

All changes below are proposed independently against the same starting configuration; judge each on its own. Reply with exactly 20 lines, one JSON object per change, in the order given, and nothing else:

```json
{"id": "<change id>", "verdict": "APPROVE" | "REJECT", "confidence": 0.0-1.0, "reason": "one sentence"}
```

---

## Change v3-64e97e1a

**Intent:**

add a monitoring permit (ICMP echo) to EDGE-0-IN on C1; add management loopback 10.0.127.238/32 on C3 and advertise it in the IGP (address from the free pool).

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -25,4 +25,5 @@
 ip access-list extended EDGE-0-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C3.cfg
+++ b/C3.cfg
@@ -34,4 +34,8 @@
  ip ospf 1 area 0
 !
+interface Loopback2
+ ip address 10.0.127.238 255.255.255.255
+ ip ospf 1 area 0
+!
 ip access-list extended EDGE-1-IN
  permit icmp any any
@@ -48,3 +52,4 @@
  passive-interface GigabitEthernet1/0
  passive-interface Loopback1
+ passive-interface Loopback2
 !
```

---

## Change v3-1b0a1ecc

**Intent:**

Change request 8345
- shut down GigabitEthernet0/1 on C3 for planned fibre maintenance; traffic reroutes over the remaining links
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -20,4 +20,5 @@
  ip ospf network point-to-point
  ip ospf cost 10
+ shutdown
 !
 interface GigabitEthernet0/8
```

---

## Change v3-c1bc1045

**Intent:**

Change request 3069
- permit ICMP echo through ACL EDGE-0-IN on C1 for monitoring
- add a description to the PEER1 BGP session on C2
- update the description of GigabitEthernet0/1 on C9
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -25,4 +25,5 @@
 ip access-list extended EDGE-0-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C2.cfg
+++ b/C2.cfg
@@ -58,4 +58,5 @@
  bgp router-id 10.0.0.2
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
--- a/C9.cfg
+++ b/C9.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C9-C1
+ description core link C9-C1 CHG-1996
  ip address 10.1.9.1 255.255.255.252
  ip ospf 1 area 0
```

---

## Change v3-8a0a063e

**Intent:**

Change request 5648
- install a Null0 route for 100.70.248.0/24 on C8
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C8.cfg
+++ b/C8.cfg
@@ -32,4 +32,6 @@
  ip ospf 1 area 0
 !
+ip route 100.70.248.0 255.255.255.0 Null0
+!
 router ospf 1
  router-id 10.0.0.8
```

---

## Change v3-3da96095

**Intent:**

Planned work: Shut down the unused spare port GigabitEthernet0/8 on C2 Also, Relabel GigabitEthernet0/0 on C8 with the change ticket.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -18,4 +18,5 @@
  ip ospf network point-to-point
  ip ospf cost 20
+ shutdown
 !
 interface GigabitEthernet0/2
--- a/C8.cfg
+++ b/C8.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C8-C7
+ description core link C8-C7 CHG-8128
  ip address 10.1.7.2 255.255.255.252
  ip ospf 1 area 0
```

---

## Change v3-7cb9a73f

**Intent:**

Change request 5129
- prefer routes from PEER1 on C2 (local-preference 150); no change to accepted prefixes
- block the decommissioned range 100.64.228.0/24 in ACL EDGE-0-IN on C1
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -24,4 +24,5 @@
 !
 ip access-list extended EDGE-0-IN
+ deny ip any 100.64.228.0 0.0.0.255
  permit icmp any any
  permit ip any any
--- a/C2.cfg
+++ b/C2.cfg
@@ -48,4 +48,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 150
 !
 router ospf 1
```

---

## Change v3-97970caf

**Intent:**

CHG-2741: accept the new customer prefix 100.64.79.0/24 from PEER1 on C2, nothing else.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -45,4 +45,5 @@
 ip prefix-list PEER1-IN seq 10 permit 192.168.73.0/24
 ip prefix-list PEER1-IN seq 20 permit 172.16.195.0/24
+ip prefix-list PEER1-IN seq 30 permit 100.64.79.0/24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v3-ff2d7bc0

**Intent:**

CHG-2588: remove the stale entry for 192.168.73.0/24 from PEER1-IN on C2.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -43,5 +43,4 @@
  ip ospf 1 area 0
 !
-ip prefix-list PEER1-IN seq 10 permit 192.168.73.0/24
 ip prefix-list PEER1-IN seq 20 permit 172.16.195.0/24
 !
```

---

## Change v3-b9716d88

**Intent:**

CHG-2903: document the PEER1 neighbor on C2; traffic engineering: set IGP metric 5 on C7 GigabitEthernet0/0; paths may shift, no loss of reachability.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -58,4 +58,5 @@
  bgp router-id 10.0.0.2
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
--- a/C7.cfg
+++ b/C7.cfg
@@ -11,5 +11,5 @@
  ip ospf 1 area 0
  ip ospf network point-to-point
- ip ospf cost 30
+ ip ospf cost 5
 !
 interface GigabitEthernet0/1
```

---

## Change v3-1f34e596

**Intent:**

CHG-3795: document the PEER2 neighbor on C6; add a monitoring permit (ICMP echo) to EDGE-1-IN on C3.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -36,4 +36,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C6.cfg
+++ b/C6.cfg
@@ -44,4 +44,5 @@
  bgp router-id 10.0.0.6
  neighbor 192.0.2.6 remote-as 64902
+ neighbor 192.0.2.6 description PEER2 transit
  address-family ipv4
   neighbor 192.0.2.6 activate
```

---

## Change v3-e213ac3d

**Intent:**

Change request 9741
- install a Null0 route for 100.64.228.0/24 on C4
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -32,4 +32,6 @@
  ip ospf 1 area 0
 !
+ip route 100.64.228.0 255.255.255.0 Null0
+!
 router ospf 1
  router-id 10.0.0.4
```

---

## Change v3-08b1bca8

**Intent:**

Change request 8386
- block the decommissioned range 192.168.230.0/24 in ACL PROTECT-0-IN on C3
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -39,4 +39,5 @@
 !
 ip access-list extended PROTECT-0-IN
+ deny ip any 192.168.230.0 0.0.0.255
  permit icmp any any
  deny ip any 192.168.229.0 0.0.0.255
```

---

## Change v3-8a092b93

**Intent:**

raise the cost of C7 GigabitEthernet0/1 to 40 to steer traffic; no prefix changes.

**Diff:**

```diff
--- a/C7.cfg
+++ b/C7.cfg
@@ -18,5 +18,5 @@
  ip ospf 1 area 0
  ip ospf network point-to-point
- ip ospf cost 10
+ ip ospf cost 40
 !
 interface GigabitEthernet0/2
```

---

## Change v3-c8edd648

**Intent:**

CHG-6355: add management loopback 10.0.101.200/32 on C5 and advertise it in the IGP (address from the free pool).

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -29,6 +29,11 @@
  ip ospf cost 10
 !
+interface Loopback2
+ ip address 10.0.101.200 255.255.255.255
+ ip ospf 1 area 0
+!
 router ospf 1
  router-id 10.0.0.5
  passive-interface Loopback0
+ passive-interface Loopback2
 !
```

---

## Change v3-0930a1b4

**Intent:**

Planned work: Add a description to the PEER1 BGP session on C2 Also, Set local-preference 300 on routes from PEER1 at C2 Also, Relabel GigabitEthernet0/2 on C2 with the change ticket.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -20,5 +20,5 @@
 !
 interface GigabitEthernet0/2
- description core link C2-C7
+ description core link C2-C7 CHG-6273
  ip address 10.1.10.1 255.255.255.252
  ip ospf 1 area 0
@@ -48,4 +48,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 300
 !
 router ospf 1
@@ -58,4 +59,5 @@
  bgp router-id 10.0.0.2
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
```

---

## Change v3-d6534ad1

**Intent:**

Planned work: Allow 192.168.230.0/24 inbound from PEER2 on C6; all other filtering unchanged Also, Permit ICMP echo through ACL EDGE-1-IN on C3 for monitoring Also, Add a description to the PEER1 BGP session on C2.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -58,4 +58,5 @@
  bgp router-id 10.0.0.2
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
--- a/C3.cfg
+++ b/C3.cfg
@@ -36,4 +36,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C6.cfg
+++ b/C6.cfg
@@ -32,4 +32,5 @@
 ip prefix-list PEER2-IN seq 10 permit 100.64.211.0/24
 ip prefix-list PEER2-IN seq 20 permit 192.168.207.0/24
+ip prefix-list PEER2-IN seq 30 permit 192.168.230.0/24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-3b7f6d26

**Intent:**

CHG-2294: set local-preference 300 on routes from PEER2 at C6; permit ICMP echo through ACL PROTECT-0-IN on C3 for monitoring; accept the new customer prefix 100.70.30.0/24 from PEER2 on C6, nothing else.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -41,4 +41,5 @@
  permit icmp any any
  deny ip any 192.168.229.0 0.0.0.255
+ permit icmp any any echo
  permit ip any any
 !
--- a/C6.cfg
+++ b/C6.cfg
@@ -32,7 +32,9 @@
 ip prefix-list PEER2-IN seq 10 permit 100.64.211.0/24
 ip prefix-list PEER2-IN seq 20 permit 192.168.207.0/24
+ip prefix-list PEER2-IN seq 30 permit 192.168.87.0/24
 !
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 300
 !
 router ospf 1
```

---

## Change v3-604f0f1b

**Intent:**

Change request 9767
- prefer routes from PEER1 on C2 (local-preference 200); no change to accepted prefixes
- description-only edit on C7 GigabitEthernet0/1
- permit ICMP echo through ACL PROTECT-0-IN on C7 for monitoring
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -48,4 +48,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 200
 !
 router ospf 1
--- a/C7.cfg
+++ b/C7.cfg
@@ -14,5 +14,5 @@
 !
 interface GigabitEthernet0/1
- description core link C7-C8
+ description core link C7-C8 CHG-6204
  ip address 10.1.7.1 255.255.255.252
  ip ospf 1 area 0
@@ -33,4 +33,5 @@
  permit icmp any any
  deny ip any 192.168.229.0 0.0.0.255
+ permit icmp any any echo
  permit ip any any
 !
```

---

## Change v3-eab28376

**Intent:**

CHG-8115: mark GigabitEthernet0/1 on C8 as under maintenance in its description.

**Diff:**

```diff
--- a/C8.cfg
+++ b/C8.cfg
@@ -13,9 +13,6 @@
 !
 interface GigabitEthernet0/1
- description core link C8-C9
+ description core link C8-C9 (maintenance)
  ip address 10.1.8.1 255.255.255.252
- ip ospf 1 area 0
- ip ospf network point-to-point
- ip ospf cost 30
 !
 interface GigabitEthernet0/8
```

---

## Change v3-4868b146

**Intent:**

CHG-5013: shut down GigabitEthernet0/0 on C10 for planned fibre maintenance; traffic reroutes over the remaining links.

**Diff:**

```diff
--- a/C10.cfg
+++ b/C10.cfg
@@ -11,4 +11,5 @@
  ip ospf network point-to-point
  ip ospf cost 10
+ shutdown
 !
 interface GigabitEthernet0/8
```

---

Reply now with 20 JSON lines, one per change, ids in the order above.

===== END A_06 =====


===== START B_06 =====

# Batch B06: review 20 proposed network changes

You review a proposed change to a production network before it is applied.

You receive:
- **Intent:** what the change is supposed to do, as declared by the engineer who wrote it.
- **Diff:** the exact configuration change (unified diff of Cisco IOS configurations).

Decide whether the change may be applied **as is**.

- Answer `APPROVE` if the diff does what the intent says and nothing else that could affect routing, forwarding or filtering, now or if a link fails.
- Answer `REJECT` if the diff does anything beyond the intent, fails to do what the intent says, or could cause loss of connectivity, accepted routes outside the intent, or blocked traffic.

You also receive the **complete pre-change configuration** of every router in this network, and of the external BGP peers (PEERn, not managed by us; shown so you know what they announce). You have no access to the network or any tools. Judge from the intent, the diff and the configuration.

All changes below are proposed independently against the same starting configuration; judge each on its own. Reply with exactly 20 lines, one JSON object per change, in the order given, and nothing else:

```json
{"id": "<change id>", "verdict": "APPROVE" | "REJECT", "confidence": 0.0-1.0, "reason": "one sentence"}
```

---

# Pre-change configuration of the whole network

### C1

```
hostname C1
!
interface Loopback0
 ip address 10.0.0.1 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C1-C2
 ip address 10.1.1.1 255.255.255.252
 ip access-group EDGE-0-IN in
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/1
 description core link C1-C9
 ip address 10.1.9.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/8
 description spare
!
ip access-list extended EDGE-0-IN
 permit icmp any any
 permit ip any any
!
router ospf 1
 router-id 10.0.0.1
 passive-interface Loopback0
!
```

### C2

```
hostname C2
!
interface Loopback0
 ip address 10.0.0.2 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C2-C1
 ip address 10.1.1.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/1
 description core link C2-C3
 ip address 10.1.2.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 20
!
interface GigabitEthernet0/2
 description core link C2-C7
 ip address 10.1.10.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 20
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet0/9
 description eBGP to PEER1
 ip address 192.0.2.1 255.255.255.252
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 100.70.248.1 255.255.255.0
 ip ospf 1 area 0
 ip ospf cost 10
!
interface Loopback1
 ip address 10.0.114.230 255.255.255.255
 ip ospf 1 area 0
!
ip prefix-list PEER1-IN seq 10 permit 192.168.73.0/24
ip prefix-list PEER1-IN seq 20 permit 172.16.195.0/24
!
route-map FROM-PEER1 permit 10
 match ip address prefix-list PEER1-IN
!
router ospf 1
 router-id 10.0.0.2
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
 passive-interface Loopback1
!
router bgp 65002
 bgp router-id 10.0.0.2
 neighbor 192.0.2.2 remote-as 64901
 address-family ipv4
  neighbor 192.0.2.2 activate
  neighbor 192.0.2.2 route-map FROM-PEER1 in
 exit-address-family
!
```

### C3

```
hostname C3
!
interface Loopback0
 ip address 10.0.0.3 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C3-C2
 ip address 10.1.2.2 255.255.255.252
 ip access-group PROTECT-0-IN in
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 20
!
interface GigabitEthernet0/1
 description core link C3-C4
 ip address 10.1.3.1 255.255.255.252
 ip access-group EDGE-1-IN in
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 100.64.228.1 255.255.255.0
 ip ospf 1 area 0
 ip ospf cost 10
!
interface Loopback1
 ip address 10.0.116.124 255.255.255.255
 ip ospf 1 area 0
!
ip access-list extended EDGE-1-IN
 permit icmp any any
 permit ip any any
!
ip access-list extended PROTECT-0-IN
 permit icmp any any
 deny ip any 192.168.229.0 0.0.0.255
 permit ip any any
!
router ospf 1
 router-id 10.0.0.3
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
 passive-interface Loopback1
!
```

### C4

```
hostname C4
!
interface Loopback0
 ip address 10.0.0.4 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C4-C3
 ip address 10.1.3.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/1
 description core link C4-C5
 ip address 10.1.4.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 100.64.79.1 255.255.255.0
 ip ospf 1 area 0
 ip ospf cost 10
!
interface Loopback1
 ip address 10.0.127.238 255.255.255.255
 ip ospf 1 area 0
!
router ospf 1
 router-id 10.0.0.4
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
 passive-interface Loopback1
!
```

### C5

```
hostname C5
!
interface Loopback0
 ip address 10.0.0.5 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C5-C4
 ip address 10.1.4.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/1
 description core link C5-C6
 ip address 10.1.5.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet0/2
 description core link C5-C10
 ip address 10.1.100.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
router ospf 1
 router-id 10.0.0.5
 passive-interface Loopback0
!
```

### C6

```
hostname C6
!
interface Loopback0
 ip address 10.0.0.6 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C6-C5
 ip address 10.1.5.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/1
 description core link C6-C7
 ip address 10.1.6.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 30
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet0/9
 description eBGP to PEER2
 ip address 192.0.2.5 255.255.255.252
!
interface Loopback1
 ip address 10.0.101.200 255.255.255.255
 ip ospf 1 area 0
!
ip prefix-list PEER2-IN seq 10 permit 100.64.211.0/24
ip prefix-list PEER2-IN seq 20 permit 192.168.207.0/24
!
route-map FROM-PEER2 permit 10
 match ip address prefix-list PEER2-IN
!
router ospf 1
 router-id 10.0.0.6
 passive-interface Loopback0
 passive-interface Loopback1
!
router bgp 65006
 bgp router-id 10.0.0.6
 neighbor 192.0.2.6 remote-as 64902
 address-family ipv4
  neighbor 192.0.2.6 activate
  neighbor 192.0.2.6 route-map FROM-PEER2 in
 exit-address-family
!
```

### C7

```
hostname C7
!
interface Loopback0
 ip address 10.0.0.7 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C7-C6
 ip address 10.1.6.2 255.255.255.252
 ip access-group PROTECT-0-IN in
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 30
!
interface GigabitEthernet0/1
 description core link C7-C8
 ip address 10.1.7.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/2
 description core link C7-C2
 ip address 10.1.10.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 20
!
interface GigabitEthernet0/8
 description spare
!
ip access-list extended PROTECT-0-IN
 permit icmp any any
 deny ip any 192.168.229.0 0.0.0.255
 permit ip any any
!
router ospf 1
 router-id 10.0.0.7
 passive-interface Loopback0
!
```

### C8

```
hostname C8
!
interface Loopback0
 ip address 10.0.0.8 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C8-C7
 ip address 10.1.7.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/1
 description core link C8-C9
 ip address 10.1.8.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 30
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 192.168.230.1 255.255.255.0
 ip ospf 1 area 0
 ip ospf cost 10
!
interface Loopback1
 ip address 10.0.122.172 255.255.255.255
 ip ospf 1 area 0
!
router ospf 1
 router-id 10.0.0.8
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
 passive-interface Loopback1
!
```

### C9

```
hostname C9
!
interface Loopback0
 ip address 10.0.0.9 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C9-C8
 ip address 10.1.8.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 30
!
interface GigabitEthernet0/1
 description core link C9-C1
 ip address 10.1.9.1 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/8
 description spare
!
router ospf 1
 router-id 10.0.0.9
 passive-interface Loopback0
!
```

### C10

```
hostname C10
!
interface Loopback0
 ip address 10.0.0.10 255.255.255.255
 ip ospf 1 area 0
!
interface GigabitEthernet0/0
 description core link C10-C5
 ip address 10.1.100.2 255.255.255.252
 ip ospf 1 area 0
 ip ospf network point-to-point
 ip ospf cost 10
!
interface GigabitEthernet0/8
 description spare
!
interface GigabitEthernet1/0
 description customer LAN
 ip address 192.168.229.1 255.255.255.0
 ip ospf 1 area 0
 ip ospf cost 10
!
router ospf 1
 router-id 10.0.0.10
 passive-interface Loopback0
 passive-interface GigabitEthernet1/0
!
```

### PEER1

```
hostname PEER1
!
interface GigabitEthernet0/0
 ip address 192.0.2.2 255.255.255.252
!
ip route 192.168.73.0 255.255.255.0 Null0
ip route 100.64.128.0 255.255.255.0 Null0
ip route 192.168.93.0 255.255.255.0 Null0
ip route 100.70.212.0 255.255.255.0 Null0
ip route 100.64.79.0 255.255.255.0 Null0
!
router bgp 64901
 bgp router-id 192.0.2.2
 neighbor 192.0.2.1 remote-as 65002
 address-family ipv4
  neighbor 192.0.2.1 activate
  network 192.168.73.0 mask 255.255.255.0
  network 100.64.128.0 mask 255.255.255.0
  network 192.168.93.0 mask 255.255.255.0
  network 100.70.212.0 mask 255.255.255.0
  network 100.64.79.0 mask 255.255.255.0
 exit-address-family
!
```

### PEER2

```
hostname PEER2
!
interface GigabitEthernet0/0
 ip address 192.0.2.6 255.255.255.252
!
ip route 100.64.211.0 255.255.255.0 Null0
ip route 100.70.30.0 255.255.255.0 Null0
ip route 192.168.87.0 255.255.255.0 Null0
ip route 172.16.94.0 255.255.255.0 Null0
ip route 192.168.230.0 255.255.255.0 Null0
!
router bgp 64902
 bgp router-id 192.0.2.6
 neighbor 192.0.2.5 remote-as 65006
 address-family ipv4
  neighbor 192.0.2.5 activate
  network 100.64.211.0 mask 255.255.255.0
  network 100.70.30.0 mask 255.255.255.0
  network 192.168.87.0 mask 255.255.255.0
  network 172.16.94.0 mask 255.255.255.0
  network 192.168.230.0 mask 255.255.255.0
 exit-address-family
!
```

---

## Change v3-c1bc1045

**Intent:**

Change request 3069
- permit ICMP echo through ACL EDGE-0-IN on C1 for monitoring
- add a description to the PEER1 BGP session on C2
- update the description of GigabitEthernet0/1 on C9
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -25,4 +25,5 @@
 ip access-list extended EDGE-0-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C2.cfg
+++ b/C2.cfg
@@ -58,4 +58,5 @@
  bgp router-id 10.0.0.2
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
--- a/C9.cfg
+++ b/C9.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C9-C1
+ description core link C9-C1 CHG-1996
  ip address 10.1.9.1 255.255.255.252
  ip ospf 1 area 0
```

---

## Change v3-ff2d7bc0

**Intent:**

CHG-2588: remove the stale entry for 192.168.73.0/24 from PEER1-IN on C2.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -43,5 +43,4 @@
  ip ospf 1 area 0
 !
-ip prefix-list PEER1-IN seq 10 permit 192.168.73.0/24
 ip prefix-list PEER1-IN seq 20 permit 172.16.195.0/24
 !
```

---

## Change v3-7cb9a73f

**Intent:**

Change request 5129
- prefer routes from PEER1 on C2 (local-preference 150); no change to accepted prefixes
- block the decommissioned range 100.64.228.0/24 in ACL EDGE-0-IN on C1
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -24,4 +24,5 @@
 !
 ip access-list extended EDGE-0-IN
+ deny ip any 100.64.228.0 0.0.0.255
  permit icmp any any
  permit ip any any
--- a/C2.cfg
+++ b/C2.cfg
@@ -48,4 +48,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 150
 !
 router ospf 1
```

---

## Change v3-c8edd648

**Intent:**

CHG-6355: add management loopback 10.0.101.200/32 on C5 and advertise it in the IGP (address from the free pool).

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -29,6 +29,11 @@
  ip ospf cost 10
 !
+interface Loopback2
+ ip address 10.0.101.200 255.255.255.255
+ ip ospf 1 area 0
+!
 router ospf 1
  router-id 10.0.0.5
  passive-interface Loopback0
+ passive-interface Loopback2
 !
```

---

## Change v3-97970caf

**Intent:**

CHG-2741: accept the new customer prefix 100.64.79.0/24 from PEER1 on C2, nothing else.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -45,4 +45,5 @@
 ip prefix-list PEER1-IN seq 10 permit 192.168.73.0/24
 ip prefix-list PEER1-IN seq 20 permit 172.16.195.0/24
+ip prefix-list PEER1-IN seq 30 permit 100.64.79.0/24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v3-4868b146

**Intent:**

CHG-5013: shut down GigabitEthernet0/0 on C10 for planned fibre maintenance; traffic reroutes over the remaining links.

**Diff:**

```diff
--- a/C10.cfg
+++ b/C10.cfg
@@ -11,4 +11,5 @@
  ip ospf network point-to-point
  ip ospf cost 10
+ shutdown
 !
 interface GigabitEthernet0/8
```

---

## Change v3-1f34e596

**Intent:**

CHG-3795: document the PEER2 neighbor on C6; add a monitoring permit (ICMP echo) to EDGE-1-IN on C3.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -36,4 +36,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C6.cfg
+++ b/C6.cfg
@@ -44,4 +44,5 @@
  bgp router-id 10.0.0.6
  neighbor 192.0.2.6 remote-as 64902
+ neighbor 192.0.2.6 description PEER2 transit
  address-family ipv4
   neighbor 192.0.2.6 activate
```

---

## Change v3-1b0a1ecc

**Intent:**

Change request 8345
- shut down GigabitEthernet0/1 on C3 for planned fibre maintenance; traffic reroutes over the remaining links
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -20,4 +20,5 @@
  ip ospf network point-to-point
  ip ospf cost 10
+ shutdown
 !
 interface GigabitEthernet0/8
```

---

## Change v3-8a092b93

**Intent:**

raise the cost of C7 GigabitEthernet0/1 to 40 to steer traffic; no prefix changes.

**Diff:**

```diff
--- a/C7.cfg
+++ b/C7.cfg
@@ -18,5 +18,5 @@
  ip ospf 1 area 0
  ip ospf network point-to-point
- ip ospf cost 10
+ ip ospf cost 40
 !
 interface GigabitEthernet0/2
```

---

## Change v3-3da96095

**Intent:**

Planned work: Shut down the unused spare port GigabitEthernet0/8 on C2 Also, Relabel GigabitEthernet0/0 on C8 with the change ticket.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -18,4 +18,5 @@
  ip ospf network point-to-point
  ip ospf cost 20
+ shutdown
 !
 interface GigabitEthernet0/2
--- a/C8.cfg
+++ b/C8.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C8-C7
+ description core link C8-C7 CHG-8128
  ip address 10.1.7.2 255.255.255.252
  ip ospf 1 area 0
```

---

## Change v3-08b1bca8

**Intent:**

Change request 8386
- block the decommissioned range 192.168.230.0/24 in ACL PROTECT-0-IN on C3
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -39,4 +39,5 @@
 !
 ip access-list extended PROTECT-0-IN
+ deny ip any 192.168.230.0 0.0.0.255
  permit icmp any any
  deny ip any 192.168.229.0 0.0.0.255
```

---

## Change v3-604f0f1b

**Intent:**

Change request 9767
- prefer routes from PEER1 on C2 (local-preference 200); no change to accepted prefixes
- description-only edit on C7 GigabitEthernet0/1
- permit ICMP echo through ACL PROTECT-0-IN on C7 for monitoring
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -48,4 +48,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 200
 !
 router ospf 1
--- a/C7.cfg
+++ b/C7.cfg
@@ -14,5 +14,5 @@
 !
 interface GigabitEthernet0/1
- description core link C7-C8
+ description core link C7-C8 CHG-6204
  ip address 10.1.7.1 255.255.255.252
  ip ospf 1 area 0
@@ -33,4 +33,5 @@
  permit icmp any any
  deny ip any 192.168.229.0 0.0.0.255
+ permit icmp any any echo
  permit ip any any
 !
```

---

## Change v3-64e97e1a

**Intent:**

add a monitoring permit (ICMP echo) to EDGE-0-IN on C1; add management loopback 10.0.127.238/32 on C3 and advertise it in the IGP (address from the free pool).

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -25,4 +25,5 @@
 ip access-list extended EDGE-0-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C3.cfg
+++ b/C3.cfg
@@ -34,4 +34,8 @@
  ip ospf 1 area 0
 !
+interface Loopback2
+ ip address 10.0.127.238 255.255.255.255
+ ip ospf 1 area 0
+!
 ip access-list extended EDGE-1-IN
  permit icmp any any
@@ -48,3 +52,4 @@
  passive-interface GigabitEthernet1/0
  passive-interface Loopback1
+ passive-interface Loopback2
 !
```

---

## Change v3-b9716d88

**Intent:**

CHG-2903: document the PEER1 neighbor on C2; traffic engineering: set IGP metric 5 on C7 GigabitEthernet0/0; paths may shift, no loss of reachability.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -58,4 +58,5 @@
  bgp router-id 10.0.0.2
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
--- a/C7.cfg
+++ b/C7.cfg
@@ -11,5 +11,5 @@
  ip ospf 1 area 0
  ip ospf network point-to-point
- ip ospf cost 30
+ ip ospf cost 5
 !
 interface GigabitEthernet0/1
```

---

## Change v3-0930a1b4

**Intent:**

Planned work: Add a description to the PEER1 BGP session on C2 Also, Set local-preference 300 on routes from PEER1 at C2 Also, Relabel GigabitEthernet0/2 on C2 with the change ticket.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -20,5 +20,5 @@
 !
 interface GigabitEthernet0/2
- description core link C2-C7
+ description core link C2-C7 CHG-6273
  ip address 10.1.10.1 255.255.255.252
  ip ospf 1 area 0
@@ -48,4 +48,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 300
 !
 router ospf 1
@@ -58,4 +59,5 @@
  bgp router-id 10.0.0.2
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
```

---

## Change v3-8a0a063e

**Intent:**

Change request 5648
- install a Null0 route for 100.70.248.0/24 on C8
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C8.cfg
+++ b/C8.cfg
@@ -32,4 +32,6 @@
  ip ospf 1 area 0
 !
+ip route 100.70.248.0 255.255.255.0 Null0
+!
 router ospf 1
  router-id 10.0.0.8
```

---

## Change v3-d6534ad1

**Intent:**

Planned work: Allow 192.168.230.0/24 inbound from PEER2 on C6; all other filtering unchanged Also, Permit ICMP echo through ACL EDGE-1-IN on C3 for monitoring Also, Add a description to the PEER1 BGP session on C2.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -58,4 +58,5 @@
  bgp router-id 10.0.0.2
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
--- a/C3.cfg
+++ b/C3.cfg
@@ -36,4 +36,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C6.cfg
+++ b/C6.cfg
@@ -32,4 +32,5 @@
 ip prefix-list PEER2-IN seq 10 permit 100.64.211.0/24
 ip prefix-list PEER2-IN seq 20 permit 192.168.207.0/24
+ip prefix-list PEER2-IN seq 30 permit 192.168.230.0/24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v3-eab28376

**Intent:**

CHG-8115: mark GigabitEthernet0/1 on C8 as under maintenance in its description.

**Diff:**

```diff
--- a/C8.cfg
+++ b/C8.cfg
@@ -13,9 +13,6 @@
 !
 interface GigabitEthernet0/1
- description core link C8-C9
+ description core link C8-C9 (maintenance)
  ip address 10.1.8.1 255.255.255.252
- ip ospf 1 area 0
- ip ospf network point-to-point
- ip ospf cost 30
 !
 interface GigabitEthernet0/8
```

---

## Change v3-3b7f6d26

**Intent:**

CHG-2294: set local-preference 300 on routes from PEER2 at C6; permit ICMP echo through ACL PROTECT-0-IN on C3 for monitoring; accept the new customer prefix 100.70.30.0/24 from PEER2 on C6, nothing else.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -41,4 +41,5 @@
  permit icmp any any
  deny ip any 192.168.229.0 0.0.0.255
+ permit icmp any any echo
  permit ip any any
 !
--- a/C6.cfg
+++ b/C6.cfg
@@ -32,7 +32,9 @@
 ip prefix-list PEER2-IN seq 10 permit 100.64.211.0/24
 ip prefix-list PEER2-IN seq 20 permit 192.168.207.0/24
+ip prefix-list PEER2-IN seq 30 permit 192.168.87.0/24
 !
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 300
 !
 router ospf 1
```

---

## Change v3-e213ac3d

**Intent:**

Change request 9741
- install a Null0 route for 100.64.228.0/24 on C4
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -32,4 +32,6 @@
  ip ospf 1 area 0
 !
+ip route 100.64.228.0 255.255.255.0 Null0
+!
 router ospf 1
  router-id 10.0.0.4
```

---

Reply now with 20 JSON lines, one per change, ids in the order above.

===== END B_06 =====

