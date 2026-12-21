# Batch 06: review 20 proposed network changes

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

## Change v2s3-00046

**Intent:**

CHG-4169: administratively disable spare port Gi0/8 on C1.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -33,4 +33,5 @@
  isis network point-to-point
  isis metric 30
+ shutdown
 !
 interface GigabitEthernet0/8
```

---

## Change v2s5-00056

**Intent:**

CHG-9726: add a maintenance note to C4 GigabitEthernet0/1; prefer routes from PEER1 on C6 (local-preference 200); no change to accepted prefixes.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -13,10 +13,7 @@
 !
 interface GigabitEthernet0/1
- description core link C4-C5
+ description core link C4-C5 (maintenance)
  ip address 10.1.4.1 255.255.255.252
  ip access-group EDGE-1-IN in
- ip ospf 1 area 0
- ip ospf network point-to-point
- ip ospf cost 30
 !
 interface GigabitEthernet0/2
--- a/C6.cfg
+++ b/C6.cfg
@@ -39,4 +39,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 200
 !
 router ospf 1
```

---

## Change v2s6-00003

**Intent:**

CHG-4438: relabel GigabitEthernet0/1 on C4 with the change ticket; enable adjacency-change logging in the IGP on C4.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C4-C5
+ description core link C4-C5 CHG-5389
  ip address 10.1.4.1 255.255.255.252
  ip router isis CORE
@@ -24,5 +24,6 @@
 router isis CORE
  net 49.0001.0000.0000.0004.00
- is-type level-2-only
+ is-type level-1
  passive-interface Loopback0
+ log-adjacency-changes
 !
```

---

## Change v2s3-00016

**Intent:**

CHG-1076: shut down the unused spare port GigabitEthernet0/8 on C7.

**Diff:**

```diff
--- a/C7.cfg
+++ b/C7.cfg
@@ -21,4 +21,5 @@
 interface GigabitEthernet0/8
  description spare
+ shutdown
 !
 interface GigabitEthernet0/9
```

---

## Change v2s6-00126

**Intent:**

Change request 7646
- relabel GigabitEthernet0/1 on C5 with the change ticket
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -13,5 +13,5 @@
 !
 interface GigabitEthernet0/1
- description core link C5-C6
+ description core link C5-C6 CHG-4278
  ip address 10.1.5.1 255.255.255.252
  ip router isis CORE
```

---

## Change v2s4-00121

**Intent:**

administratively disable spare port Gi0/8 on C2; update the description of GigabitEthernet0/2 on C1.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -20,5 +20,5 @@
 !
 interface GigabitEthernet0/2
- description core link C1-C4
+ description core link C1-C4 CHG-4009
  ip address 10.1.8.1 255.255.255.252
  ip router isis CORE
--- a/C2.cfg
+++ b/C2.cfg
@@ -21,4 +21,5 @@
 interface GigabitEthernet0/8
  description spare
+ shutdown
 !
 interface GigabitEthernet0/9
```

---

## Change v2s4-00005

**Intent:**

Change request 4889
- enable sending BGP communities to PEER1 on C2; accepted routes unchanged
- add a description to the PEER3 BGP session on C4
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -48,4 +48,5 @@
   neighbor 192.0.2.2 activate
   neighbor 192.0.2.2 route-map FROM-PEER1 in
+  neighbor 192.0.2.2 send-community
  exit-address-family
 !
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

## Change v2s3-00098

**Intent:**

mark GigabitEthernet0/2 on C1 as under maintenance in its description.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -20,9 +20,6 @@
 !
 interface GigabitEthernet0/2
- description core link C1-C5
+ description core link C1-C5 (maintenance)
  ip address 10.1.9.1 255.255.255.252
- ip router isis CORE
- isis network point-to-point
- isis metric 30
 !
 interface GigabitEthernet0/8
```

---

## Change v2s6-00028

**Intent:**

CHG-2352: install a Null0 route for 100.65.200.0/24 on C1.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -47,4 +47,6 @@
  match ip address prefix-list PEER2-IN
 !
+ip route 100.65.200.0 255.255.255.0 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0001.00
```

---

## Change v2s5-00034

**Intent:**

accept the new customer prefix 192.168.137.0/24 from PEER1 on C4, nothing else; permit ICMP echo through ACL EDGE-1-IN on C5 for monitoring.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -35,4 +35,5 @@
 ip prefix-list PEER1-IN seq 10 permit 172.16.97.0/24
 ip prefix-list PEER1-IN seq 20 permit 100.99.62.0/24
+ip prefix-list PEER1-IN seq 30 permit 172.16.241.0/24
 !
 route-map FROM-PEER1 permit 10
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

## Change v2s3-00069

**Intent:**

Planned work: Add management loopback 10.0.137.129/32 on C2 and advertise it in the IGP.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -26,4 +26,8 @@
  ip address 192.0.2.1 255.255.255.252
 !
+interface Loopback1
+ ip address 10.0.137.129 255.255.255.255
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

## Change v2s5-00143

**Intent:**

raise the cost of C2 GigabitEthernet0/0 to 50 to steer traffic; no prefix changes.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -10,5 +10,5 @@
  ip router isis CORE
  isis network point-to-point
- isis metric 10
+ isis metric 50
 !
 interface GigabitEthernet0/1
```

---

## Change v2s6-00072

**Intent:**

Planned work: Allow 192.168.154.0/24 inbound from PEER2 on C1; all other filtering unchanged.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -33,4 +33,5 @@
 ip prefix-list PEER2-IN seq 10 permit 100.64.96.0/24
 ip prefix-list PEER2-IN seq 20 permit 100.99.163.0/24
+ip prefix-list PEER2-IN seq 30 permit 192.168.154.0/24 le 32
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v2s3-00033

**Intent:**

Planned work: Document the PEER2 neighbor on C1 Also, Relabel GigabitEthernet0/0 on C9 with the change ticket Also, Permit ICMP echo through ACL EDGE-1-IN on C6 for monitoring.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -41,4 +41,5 @@
  bgp router-id 10.0.0.1
  neighbor 192.0.2.6 remote-as 64902
+ neighbor 192.0.2.6 description PEER2 transit
  address-family ipv4
   neighbor 192.0.2.6 activate
--- a/C6.cfg
+++ b/C6.cfg
@@ -32,4 +32,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C9.cfg
+++ b/C9.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C9-C8
+ description core link C9-C8 CHG-3352
  ip address 10.1.8.2 255.255.255.252
  ip router isis CORE
```

---

## Change v2s3-00136

**Intent:**

add a monitoring permit (ICMP echo) to EDGE-1-IN on C3.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -25,4 +25,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
```

---

## Change v2s4-00052

**Intent:**

Change request 4226
- log IGP adjacency changes on C4
- set local-preference 300 on routes from PEER2 at C5
- permit ICMP echo through ACL EDGE-1-IN on C2 for monitoring
Expected impact: as stated, nothing else.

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
--- a/C4.cfg
+++ b/C4.cfg
@@ -26,3 +26,5 @@
  is-type level-2-only
  passive-interface Loopback0
+ passive-interface GigabitEthernet0/0
+ log-adjacency-changes
 !
--- a/C5.cfg
+++ b/C5.cfg
@@ -37,4 +37,5 @@
 route-map FROM-PEER2 permit 10
  match ip address prefix-list PEER2-IN
+ set local-preference 300
 !
 router isis CORE
```

---

## Change v2s3-00023

**Intent:**

Planned work: Description-only edit on C4 GigabitEthernet0/2.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -20,5 +20,5 @@
 !
 interface GigabitEthernet0/2
- description core link C4-C1
+ description core link C4-C1 CHG-2411
  ip address 10.1.8.2 255.255.255.252
  ip router isis CORE
```

---

## Change v2s3-00064

**Intent:**

Planned work: Add management loopback 10.0.159.103/32 on C2 and advertise it in the IGP.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -22,7 +22,12 @@
  description spare
 !
+interface Loopback1
+ ip address 10.0.159.103 255.255.255.0
+ ip router isis CORE
+!
 router isis CORE
  net 49.0001.0000.0000.0002.00
  is-type level-2-only
  passive-interface Loopback0
+ passive-interface Loopback1
 !
```

---

## Change v2s5-00117

**Intent:**

CHG-5369: permit ICMP echo through ACL EDGE-1-IN on C3 for monitoring; prefer routes from PEER3 on C7 (local-preference 200); no change to accepted prefixes; relabel GigabitEthernet0/0 on C8 with the change ticket.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -25,4 +25,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C7.cfg
+++ b/C7.cfg
@@ -32,4 +32,5 @@
 route-map FROM-PEER3 permit 10
  match ip address prefix-list PEER3-IN
+ set local-preference 200
 !
 router isis CORE
--- a/C8.cfg
+++ b/C8.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C8-C7
+ description core link C8-C7 CHG-5487
  ip address 10.1.7.2 255.255.255.252
  ip router isis CORE
```

---

## Change v2s6-00035

**Intent:**

Change request 5182
- turn on send-community toward PEER2 at C1
- relabel GigabitEthernet0/0 on C5 with the change ticket
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -57,5 +57,5 @@
  address-family ipv4
   neighbor 192.0.2.6 activate
-  neighbor 192.0.2.6 route-map FROM-PEER2 in
+  neighbor 192.0.2.6 send-community
  exit-address-family
 !
--- a/C5.cfg
+++ b/C5.cfg
@@ -6,5 +6,5 @@
 !
 interface GigabitEthernet0/0
- description core link C5-C4
+ description core link C5-C4 CHG-3784
  ip address 10.1.4.2 255.255.255.252
  ip router isis CORE
```

---

Reply now with 20 JSON lines, one per change, ids in the order above.
