# AgroAdvise v4 — Engine 4 Testing & Validation Report

## 1. Test Matrix (`test_agroadvise_integration.py`)
| Test ID | Target Engine(s) | Scenario Tested | Expected Result |
| :--- | :--- | :--- | :--- |
| `TC-01` | Engine 1 | Negative `area_acres` inserted directly bypassing UI form | Rejected by database constraint |
| `TC-02` | Engine 1 | Out-of-range `soil_ph` or missing `farmer_id` FK | Rejected by database constraint |
| `TC-03` | Engine 2 + Engine 3 | Farmer generates advisory on own low-moisture, low-N plot | Returns `HIGH` risk, irrigation & fertilizer advice |
| `TC-04` | Engine 3 | Farmer attempts to generate advisory on another farmer's field | Blocked with `UnauthorizedRoleError` |
| `TC-05` | Engine 3 + Engine 1 | Agronomist accesses plot, then tampered moisture state is caught | Allowed initially; tampered state rejected on server |

## 2. Defect Log & Root Cause Notes
| Defect ID | Severity | Summary | Root Cause | Fix |
| :--- | :--- | :--- | :--- | :--- |
| `DEF-01` | High | Invalid negative land area or bad pH could bypass client form checks | Validation existed only in UI forms | Added SQL `CHECK` constraints + server payload re-validation |
| `DEF-02` | Medium | Cross-farmer field ID tampering could read/generate advisories for another plot | Missing server-side `actor_id` vs `field.farmer_id` ownership check | Enforced role & ownership check in Engine 3 |
| `DEF-03` | Low | Batch advisories were not ordered by urgency | No priority data structure used | Added `AdvisoryPriorityQueue` (binary min-heap) in Engine 2 |

## 3. Version Control & Release (`v4.0.0`)
- Four independent engine folders ready for individual gate evaluation and `v4.0.0` tagging.
