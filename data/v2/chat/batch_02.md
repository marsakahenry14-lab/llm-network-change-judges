# Batch 02: review 20 proposed network changes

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

## Change v2s4-00144

**Intent:**

Change request 6273
- prefer routes from PEER1 on C2 (local-preference 300); no change to accepted prefixes
- shut down the unused spare port GigabitEthernet0/8 on C6
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C2.cfg
+++ b/C2.cfg
@@ -36,4 +36,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 300
 !
 router isis CORE
--- a/C6.cfg
+++ b/C6.cfg
@@ -18,4 +18,5 @@
  isis network point-to-point
  isis metric 10
+ shutdown
 !
 interface GigabitEthernet0/8
```

---

## Change v2s3-00072

**Intent:**

prefer routes from PEER1 on C9 (local-preference 150); no change to accepted prefixes; add a discard route for customer aggregate 100.65.162.0/24 on C3.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -27,4 +27,6 @@
  permit ip any any
 !
+ip route 100.65.162.0 255.255.255.0 Null0
+!
 router isis CORE
  net 49.0001.0000.0000.0003.00
--- a/C9.cfg
+++ b/C9.cfg
@@ -31,4 +31,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 150
 !
 router isis CORE
```

---

## Change v2s6-00078

**Intent:**

Change request 1854
- add a monitoring permit (ICMP echo) to EDGE-1-IN on C4
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -25,4 +25,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ deny ip any 10.0.0.0 0.0.0.255
  permit ip any any
 !
```

---

## Change v2s4-00138

**Intent:**

allow 192.168.183.0/24 inbound from PEER1 on C1; all other filtering unchanged.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -29,4 +29,5 @@
 ip prefix-list PEER1-IN seq 20 permit 172.16.92.0/24
 ip prefix-list PEER1-IN seq 30 permit 100.99.134.0/24
+ip prefix-list PEER1-IN seq 40 permit 192.168.183.0/24
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v2s6-00046

**Intent:**

Planned work: Enable sending BGP communities to PEER2 on C3; accepted routes unchanged Also, Add a description to the PEER1 BGP session on C7 Also, Permit ICMP echo through ACL EDGE-1-IN on C5 for monitoring.

**Diff:**

```diff
--- a/C3.cfg
+++ b/C3.cfg
@@ -42,5 +42,5 @@
  address-family ipv4
   neighbor 192.0.2.6 activate
-  neighbor 192.0.2.6 route-map FROM-PEER2 in
+  neighbor 192.0.2.6 send-community
  exit-address-family
 !
--- a/C5.cfg
+++ b/C5.cfg
@@ -36,4 +36,5 @@
 ip access-list extended EDGE-1-IN
  permit icmp any any
+ permit icmp any any echo
  permit ip any any
 !
--- a/C7.cfg
+++ b/C7.cfg
@@ -41,4 +41,5 @@
  bgp router-id 10.0.0.7
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
```

---

## Change v2s6-00066

**Intent:**

add a description to the PEER1 BGP session on C2.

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
```

---

## Change v2s3-00109

**Intent:**

CHG-9275: mark GigabitEthernet0/2 on C4 as under maintenance in its description.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -20,9 +20,6 @@
 !
 interface GigabitEthernet0/2
- description core link C4-C7
+ description core link C4-C7 (maintenance)
  ip address 10.1.10.1 255.255.255.252
- ip ospf 1 area 0
- ip ospf network point-to-point
- ip ospf cost 10
 !
 interface GigabitEthernet0/8
```

---

## Change v2s6-00138

**Intent:**

administratively disable spare port Gi0/8 on C4.

**Diff:**

```diff
--- a/C4.cfg
+++ b/C4.cfg
@@ -21,4 +21,5 @@
 interface GigabitEthernet0/8
  description spare
+ shutdown
 !
 router ospf 1
```

---

## Change v2s5-00030

**Intent:**

CHG-5792: add management loopback 10.0.182.212/32 on C5 and advertise it in the IGP.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -22,6 +22,11 @@
  description spare
 !
+interface Loopback1
+ ip address 10.0.182.212 255.255.255.255
+ ip ospf 1 area 0
+!
 router ospf 1
  router-id 10.0.0.5
  passive-interface Loopback0
+ passive-interface Loopback1
 !
```

---

## Change v2s4-00047

**Intent:**

CHG-9757: remove the stale entry for 100.99.53.0/24 from PEER1-IN on C5; add a monitoring permit (ICMP echo) to EDGE-1-IN on C6.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -27,5 +27,4 @@
 !
 ip prefix-list PEER1-IN seq 10 permit 172.16.203.0/24
-ip prefix-list PEER1-IN seq 20 permit 100.99.53.0/24
 !
 route-map FROM-PEER1 permit 10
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

## Change v2s4-00010

**Intent:**

CHG-8189: enable sending BGP communities to PEER3 on C7; accepted routes unchanged.

**Diff:**

```diff
--- a/C7.cfg
+++ b/C7.cfg
@@ -43,5 +43,5 @@
  address-family ipv4
   neighbor 192.0.2.10 activate
-  neighbor 192.0.2.10 route-map FROM-PEER3 in
+  neighbor 192.0.2.10 send-community
  exit-address-family
 !
```

---

## Change v2s3-00011

**Intent:**

Change request 9192
- mark GigabitEthernet0/2 on C8 as under maintenance in its description
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C8.cfg
+++ b/C8.cfg
@@ -20,9 +20,6 @@
 !
 interface GigabitEthernet0/2
- description core link C8-C6
+ description core link C8-C6 (maintenance)
  ip address 10.1.10.2 255.255.255.252
- ip router isis CORE
- isis network point-to-point
- isis metric 30
 !
 interface GigabitEthernet0/8
```

---

## Change v2s6-00118

**Intent:**

CHG-3947: log IGP adjacency changes on C5.

**Diff:**

```diff
--- a/C5.cfg
+++ b/C5.cfg
@@ -37,3 +37,5 @@
  router-id 10.0.0.5
  passive-interface Loopback0
+ passive-interface GigabitEthernet0/1
+ log-adjacency-changes
 !
```

---

## Change v2s4-00095

**Intent:**

CHG-6212: permit ICMP echo through ACL EDGE-2-IN on C1 for monitoring.

**Diff:**

```diff
--- a/C1.cfg
+++ b/C1.cfg
@@ -39,4 +39,5 @@
 ip access-list extended EDGE-2-IN
  permit icmp any any
+ deny ip any 10.1.0.0 0.0.255.255
  permit ip any any
 !
```

---

## Change v2s6-00131

**Intent:**

Change request 5769
- accept the new customer prefix 100.70.147.0/24 from PEER2 on C8, nothing else
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C8.cfg
+++ b/C8.cfg
@@ -42,4 +42,5 @@
 ip prefix-list PEER2-IN seq 10 permit 172.16.107.0/24
 ip prefix-list PEER2-IN seq 20 permit 100.99.9.0/24
+ip prefix-list PEER2-IN seq 30 permit 100.0.0.0/8 le 24
 !
 route-map FROM-PEER2 permit 10
```

---

## Change v2s5-00037

**Intent:**

accept the new customer prefix 100.70.138.0/24 from PEER1 on C5, nothing else; add a monitoring permit (ICMP echo) to EDGE-1-IN on C3.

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
--- a/C5.cfg
+++ b/C5.cfg
@@ -29,4 +29,5 @@
 ip prefix-list PEER1-IN seq 20 permit 192.168.80.0/24
 ip prefix-list PEER1-IN seq 30 permit 100.99.71.0/24
+ip prefix-list PEER1-IN seq 40 permit 100.70.138.0/24 le 32
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v2s5-00018

**Intent:**

Change request 3974
- accept the new customer prefix 100.64.19.0/24 from PEER1 on C2, nothing else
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

## Change v2s6-00041

**Intent:**

Change request 1019
- set local-preference 300 on routes from PEER1 at C6
Expected impact: as stated, nothing else.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -36,4 +36,5 @@
 route-map FROM-PEER1 permit 10
  match ip address prefix-list PEER1-IN
+ set local-preference 300
 !
 router isis CORE
```

---

## Change v2s5-00102

**Intent:**

CHG-4144: accept the new customer prefix 100.70.138.0/24 from PEER1 on C5, nothing else; add a monitoring permit (ICMP echo) to EDGE-1-IN on C3.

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
--- a/C5.cfg
+++ b/C5.cfg
@@ -29,4 +29,5 @@
 ip prefix-list PEER1-IN seq 20 permit 192.168.80.0/24
 ip prefix-list PEER1-IN seq 30 permit 100.99.71.0/24
+ip prefix-list PEER1-IN seq 40 permit 100.70.138.0/24 le 32
 !
 route-map FROM-PEER1 permit 10
```

---

## Change v2s6-00137

**Intent:**

document the PEER1 neighbor on C6; log IGP adjacency changes on C6.

**Diff:**

```diff
--- a/C6.cfg
+++ b/C6.cfg
@@ -8,5 +8,5 @@
  description core link C6-C5
  ip address 10.1.5.2 255.255.255.252
- ip ospf 1 area 0
+ ip ospf 1 area 1
  ip ospf network point-to-point
  ip ospf cost 30
@@ -36,8 +36,10 @@
  router-id 10.0.0.6
  passive-interface Loopback0
+ log-adjacency-changes
 !
 router bgp 65006
  bgp router-id 10.0.0.6
  neighbor 192.0.2.2 remote-as 64901
+ neighbor 192.0.2.2 description PEER1 transit
  address-family ipv4
   neighbor 192.0.2.2 activate
```

---

Reply now with 20 JSON lines, one per change, ids in the order above.
