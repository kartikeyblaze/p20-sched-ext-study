# Ryzen 5 5600X third-machine results summary

Total result rows: 525 from 8 CSVs.

## sweep_summary.csv (265 rows)

### sched=bpf, cfg=default, hogs=12 (n=2)
  wake_p99_us: 1148 (326-1970); wake_p99_9_us: 1686 (919-2452); req_p99_us: 1.39e+04 (8688-19104); avg_rps: 274.7 (188.57-360.83); hog_bogo_ops_s: 1.754e+04 (16868-18206)

### sched=bpf, cfg=default, hogs=24 (n=3)
  wake_p99_us: 3212 (12-3828); wake_p99_9_us: 3732 (212-5112); req_p99_us: 4.192e+04 (9968-43712); avg_rps: 243.1 (130.5-317.63); hog_bogo_ops_s: 1.766e+04 (17217-18390)

### sched=bpfland, cfg=all-domains, hogs=24 (n=5)
  wake_p99_us: 4424 (3812-6472); wake_p99_9_us: 6552 (6072-7992); req_p99_us: 4.666e+04 (42816-53184); avg_rps: 234.3 (172.43-244.1); hog_bogo_ops_s: 1.761e+04 (17532-17963)

### sched=bpfland, cfg=default, hogs=0 (n=10)
  wake_p99_us: 5 (5-5); wake_p99_9_us: 6 (5-6); req_p99_us: 3960 (3948-3988); avg_rps: 516.8 (513.87-517.67)

### sched=bpfland, cfg=default, hogs=12 (n=15)
  wake_p99_us: 237 (138-314); wake_p99_9_us: 767 (667-931); req_p99_us: 8336 (8056-8688); avg_rps: 368 (361.27-370.27); hog_bogo_ops_s: 1.682e+04 (16801-16867)

### sched=bpfland, cfg=default, hogs=24 (n=10)
  wake_p99_us: 5896 (3716-8240); wake_p99_9_us: 6496 (5096-8560); req_p99_us: 4.691e+04 (40384-59456); avg_rps: 228.8 (192.2-248.23); hog_bogo_ops_s: 1.767e+04 (17558-17919)

### sched=bpfland, cfg=default, hogs=6 (n=10)
  wake_p99_us: 6 (6-6); wake_p99_9_us: 22.5 (8-67); req_p99_us: 7320 (7160-7528); avg_rps: 383.2 (373.43-392.53); hog_bogo_ops_s: 1.199e+04 (11957-12027)

### sched=bpfland, cfg=no-preemption, hogs=24 (n=5)
  wake_p99_us: 2996 (2996-2996); wake_p99_9_us: 3172 (3004-3820); req_p99_us: 5.946e+04 (58816-59712); avg_rps: 105.4 (102.87-112.5); hog_bogo_ops_s: 1.844e+04 (18420-18546)

### sched=bpfland, cfg=no-vtime-borrowing, hogs=24 (n=5)
  wake_p99_us: 6136 (4152-6456); wake_p99_9_us: 6584 (4568-6744); req_p99_us: 7.13e+04 (24672-156928); avg_rps: 94.8 (52.37-158.93); hog_bogo_ops_s: 1.872e+04 (18323-18936)

### sched=eevdf, cfg=default, hogs=0 (n=10)
  wake_p99_us: 4 (4-5); wake_p99_9_us: 50 (6-66); req_p99_us: 4008 (3972-4076); avg_rps: 512 (504.8-516.77)

### sched=eevdf, cfg=default, hogs=12 (n=15)
  wake_p99_us: 1930 (1782-2260); wake_p99_9_us: 2484 (2460-3212); req_p99_us: 1.195e+04 (11856-20704); avg_rps: 191.4 (182.67-193.23); hog_bogo_ops_s: 1.817e+04 (18134-18241)

### sched=eevdf, cfg=default, hogs=24 (n=10)
  wake_p99_us: 3212 (3212-3212); wake_p99_9_us: 3520 (3228-4104); req_p99_us: 4.186e+04 (39616-44736); avg_rps: 128.1 (122.8-137); hog_bogo_ops_s: 1.834e+04 (18299-18387)

### sched=eevdf, cfg=default, hogs=6 (n=10)
  wake_p99_us: 5 (5-5); wake_p99_9_us: 6 (5-6); req_p99_us: 6296 (6232-6312); avg_rps: 408.9 (403.87-412.13); hog_bogo_ops_s: 1.197e+04 (11848-12025)

### sched=eevdf, cfg=hogs-SCHED_IDLE, hogs=12 (n=10)
  wake_p99_us: 1610 (1610-1610); wake_p99_9_us: 1614 (1614-1614); req_p99_us: 1.022e+04 (9808-11664); avg_rps: 284.9 (266.8-303.07); hog_bogo_ops_s: 1.713e+04 (17060-17157)

### sched=eevdf, cfg=hogs-nice19, hogs=12 (n=10)
  wake_p99_us: 1610 (1610-1610); wake_p99_9_us: 1700 (1618-1998); req_p99_us: 2.176e+04 (21600-22368); avg_rps: 178.1 (167.57-187.6); hog_bogo_ops_s: 1.787e+04 (17795-17911)

### sched=eevdf, cfg=pinned, hogs=0 (n=5)
  wake_p99_us: 4 (4-5); wake_p99_9_us: 98 (91-101); req_p99_us: 4076 (4036-4092); avg_rps: 509.1 (505.67-514.87)

### sched=eevdf, cfg=pinned, hogs=12 (n=5)
  wake_p99_us: 1626 (1606-1994); wake_p99_9_us: 2492 (2460-3212); req_p99_us: 2.307e+04 (16480-24672); avg_rps: 157.1 (105.67-191); hog_bogo_ops_s: 1.824e+04 (18135-18399)

### sched=eevdf, cfg=pinned, hogs=24 (n=5)
  wake_p99_us: 3212 (3212-3228); wake_p99_9_us: 4280 (3492-4328); req_p99_us: 6.202e+04 (60352-64064); avg_rps: 83.3 (79.27-101.3); hog_bogo_ops_s: 1.852e+04 (18481-18610)

### sched=eevdf, cfg=pinned, hogs=6 (n=5)
  wake_p99_us: 5 (5-5); wake_p99_9_us: 6 (5-10); req_p99_us: 6312 (6296-7512); avg_rps: 406.3 (404.17-407.1); hog_bogo_ops_s: 1.196e+04 (11917-11982)

### sched=eevdf, cfg=scx-eevdf, hogs=0 (n=5)
  wake_p99_us: 5 (5-6); wake_p99_9_us: 14 (9-52); req_p99_us: 4012 (3964-4136); avg_rps: 512.2 (510.6-515.83)

### sched=eevdf, cfg=scx-eevdf, hogs=12 (n=5)
  wake_p99_us: 3916 (2860-5384); wake_p99_9_us: 5640 (5640-5656); req_p99_us: 1.91e+04 (18208-20960); avg_rps: 175.1 (168.77-180.23); hog_bogo_ops_s: 1.822e+04 (18216-18233)

### sched=eevdf, cfg=scx-eevdf, hogs=24 (n=5)
  wake_p99_us: 5640 (5640-5640); wake_p99_9_us: 5688 (5656-5800); req_p99_us: 1.451e+04 (14288-27744); avg_rps: 179.4 (172.57-181.17); hog_bogo_ops_s: 1.815e+04 (18135-18174)

### sched=eevdf, cfg=scx-eevdf, hogs=6 (n=5)
  wake_p99_us: 8 (8-8); wake_p99_9_us: 10 (10-11); req_p99_us: 6296 (6296-6312); avg_rps: 407 (402.97-408.7); hog_bogo_ops_s: 1.199e+04 (11977-12005)

### sched=eevdf, cfg=short-slice-1000us, hogs=12 (n=10)
  wake_p99_us: 3044 (3044-3060); wake_p99_9_us: 3208 (3180-3228); req_p99_us: 2.765e+04 (24992-33728); avg_rps: 109.7 (107.63-111.3); hog_bogo_ops_s: 1.865e+04 (18585-18698)

### sched=eevdf, cfg=short-slice-100us, hogs=12 (n=10)
  wake_p99_us: 859 (697-921); wake_p99_9_us: 1058 (925-1134); req_p99_us: 4.282e+04 (23648-43968); avg_rps: 103.6 (101.5-104.93); hog_bogo_ops_s: 1.85e+04 (18389-18583)

### sched=eevdf, cfg=short-slice-500us, hogs=12 (n=10)
  wake_p99_us: 1622 (1610-1634); wake_p99_9_us: 1828 (1666-2060); req_p99_us: 3.974e+04 (33088-42176); avg_rps: 106.8 (104.07-108.8); hog_bogo_ops_s: 1.862e+04 (18481-18669)

### sched=lavd, cfg=cpu-order, hogs=12 (n=5)
  wake_p99_us: 12 (11-13); wake_p99_9_us: 245 (28-292); req_p99_us: 9328 (9264-9488); avg_rps: 323.7 (322.73-328.73); hog_bogo_ops_s: 1.711e+04 (17081-17122)

### sched=lavd, cfg=default, hogs=0 (n=5)
  wake_p99_us: 10 (8-11); wake_p99_9_us: 187 (67-191); req_p99_us: 4012 (3964-4044); avg_rps: 514.6 (510.5-521.2)

### sched=lavd, cfg=default, hogs=12 (n=5)
  wake_p99_us: 13 (13-14); wake_p99_9_us: 200 (149-420); req_p99_us: 9232 (9168-9264); avg_rps: 330.2 (327.87-331.83); hog_bogo_ops_s: 1.709e+04 (17072-17141)

### sched=lavd, cfg=default, hogs=24 (n=5)
  wake_p99_us: 11 (11-11); wake_p99_9_us: 65 (17-413); req_p99_us: 1.006e+04 (10000-10288); avg_rps: 319.2 (318.47-322.1); hog_bogo_ops_s: 1.714e+04 (17126-17176)

### sched=lavd, cfg=default, hogs=6 (n=5)
  wake_p99_us: 9 (9-10); wake_p99_9_us: 102 (76-105); req_p99_us: 7272 (7224-7464); avg_rps: 444.3 (434.53-447); hog_bogo_ops_s: 1.155e+04 (11526-11633)

### sched=lavd, cfg=no-core-compaction, hogs=12 (n=5)
  wake_p99_us: 13 (11-14); wake_p99_9_us: 167 (38-346); req_p99_us: 9424 (9360-9520); avg_rps: 323.3 (322.2-327); hog_bogo_ops_s: 1.712e+04 (17095-17159)

### sched=lavd, cfg=no-preemption, hogs=12 (n=5)
  wake_p99_us: 12 (12-14); wake_p99_9_us: 72 (19-837); req_p99_us: 9456 (9360-9488); avg_rps: 322.9 (321-326.1); hog_bogo_ops_s: 1.71e+04 (17085-17135)

### sched=lavd, cfg=performance, hogs=12 (n=5)
  wake_p99_us: 12 (11-13); wake_p99_9_us: 188 (20-635); req_p99_us: 9360 (9296-9488); avg_rps: 323.6 (321.4-326.43); hog_bogo_ops_s: 1.712e+04 (17081-17147)

### sched=lavd, cfg=pinned, hogs=0 (n=5)
  wake_p99_us: 10 (7-11); wake_p99_9_us: 185 (61-186); req_p99_us: 4004 (3996-4052); avg_rps: 513.4 (512.63-516.5)

### sched=lavd, cfg=pinned, hogs=12 (n=5)
  wake_p99_us: 14 (14-15); wake_p99_9_us: 57 (28-495); req_p99_us: 1.019e+04 (10064-10320); avg_rps: 309.4 (305.6-311.5); hog_bogo_ops_s: 1.728e+04 (17229-17305)

### sched=lavd, cfg=pinned, hogs=24 (n=5)
  wake_p99_us: 11 (11-11); wake_p99_9_us: 55 (19-183); req_p99_us: 1.083e+04 (10288-11088); avg_rps: 306.9 (303.43-311.8); hog_bogo_ops_s: 1.727e+04 (17242-17297)

### sched=lavd, cfg=pinned, hogs=6 (n=5)
  wake_p99_us: 10 (9-10); wake_p99_9_us: 105 (87-109); req_p99_us: 6232 (6184-6248); avg_rps: 460.9 (456.47-469.2); hog_bogo_ops_s: 1.151e+04 (11455-11592)

### sched=lavd, cfg=powersave, hogs=12 (n=5)
  wake_p99_us: 13 (12-14); wake_p99_9_us: 176 (79-231); req_p99_us: 9424 (9328-9616); avg_rps: 321.8 (316.3-324.43); hog_bogo_ops_s: 1.709e+04 (17066-17152)

## rusty_summary.csv (15 rows)

### sched=eevdf, cfg=default (n=5)
  sysbench_events_per_s: 1.277e+04 (12770.9-12772.7); hog_total_bogo_ops_s: 1.954e+04 (19528-19569); jain_index: 0.9999 (0.9999-1); context_switches: 1.108e+04 (10879-11200); cpu_migrations: 70 (67-88)

### sched=rusty, cfg=default (n=5)
  sysbench_events_per_s: 1.279e+04 (12786.5-12790.7); hog_total_bogo_ops_s: 1.952e+04 (19513-19562); jain_index: 1 (1-1); context_switches: 1.225e+04 (12157-13068); cpu_migrations: 6029 (5971-6099)

### sched=rusty, cfg=nolb (n=5)
  sysbench_events_per_s: 1.279e+04 (12787.3-12790); hog_total_bogo_ops_s: 1.954e+04 (19506-19608); jain_index: 1 (1-1); context_switches: 1.25e+04 (12063-12614); cpu_migrations: 6109 (5898-6212)

## p2dq_summary.csv (35 rows)

### sched=eevdf, cfg=default (n=10)
  wake_p99_us: 1548 (1230-1626); wake_p99_9_us: 1664 (1646-2316); req_p99_us: 1.397e+04 (11248-16928); avg_rps: 285.2 (250.8-322.43); context_switches: 2.037e+06 (453452-3.5678e+06); cpu_migrations: 9.591e+04 (35840-159574); fio_read_iops: 2.075e+05 (55012-364000); cache_misses: 1.818e+10 (1.48997e+10-2.12847e+10)

### sched=p2dq, cfg=--deadline (n=10)
  wake_p99_us: 1838 (1378-2002); wake_p99_9_us: 2297 (1998-2980); req_p99_us: 9728 (8784-10576); avg_rps: 272.8 (243.67-303.23); context_switches: 7.905e+05 (400370-1.19785e+06); cpu_migrations: 3.972e+05 (259750-539817); fio_read_iops: 1.687e+05 (15254-326000); cache_misses: 1.839e+10 (1.5779e+10-2.0891e+10)

### sched=p2dq, cfg=default (n=10)
  wake_p99_us: 2199 (1994-2860); wake_p99_9_us: 4358 (2996-5256); req_p99_us: 1.298e+04 (12688-13456); avg_rps: 249.2 (232.77-263.93); context_switches: 7.396e+05 (381291-1.11679e+06); cpu_migrations: 3.483e+05 (245004-450164); fio_read_iops: 1.534e+05 (14498-320000); cache_misses: 1.776e+10 (1.59532e+10-1.967e+10)

### sched=p2dq, cfg=interactive (n=5)
  wake_p99_us: 1990 (1982-1998); wake_p99_9_us: 2996 (2948-3004); req_p99_us: 1.253e+04 (12368-12944); avg_rps: 234.5 (232.67-235.73); context_switches: 3.723e+05 (366169-372837); cpu_migrations: 2.534e+05 (246581-254192); fio_read_iops: 2.95e+05 (291000-295000); cache_misses: 1.597e+10 (1.58952e+10-1.6213e+10)

## rusty_imbalanced_summary.csv (30 rows)

### sched=eevdf, cfg=imbalanced (n=10)
  hog_total_bogo_ops_s: 2.209e+04 (19819-22412); context_switches: 1.836e+04 (17532-18949); cpu_migrations: 390.5 (310-456); jain_cpu_time: 0.7677 (0.767577-0.767839)

### sched=rusty, cfg=imbalanced (n=10)
  hog_total_bogo_ops_s: 2.046e+04 (19545-21574); context_switches: 1.985e+04 (19204-20698); cpu_migrations: 3316 (3054-3539); jain_cpu_time: 0.7678 (0.7676-0.768073)

### sched=rusty, cfg=no-load-balance (n=10)
  hog_total_bogo_ops_s: 2.003e+04 (18573-21273); context_switches: 1.988e+04 (18716-21043); cpu_migrations: 3305 (3119-3706); jain_cpu_time: 0.7677 (0.767658-0.768023)

## energy_summary.csv (70 rows)

### sched=cosmos, cfg=default (n=10)
  wake_p99_us: 29.5 (27-57); req_p99_us: 8848 (8688-9008); avg_rps: 335 (332.13-336.4); energy_pkg_J: 329.1 (327.97-329.47)

### sched=eevdf, cfg=default (n=10)
  wake_p99_us: 1622 (1622-1622); req_p99_us: 1.613e+04 (15600-16736); avg_rps: 256.6 (252.4-259.67); energy_pkg_J: 329.3 (328.99-329.63)

### sched=lavd, cfg=default (n=10)
  wake_p99_us: 30.5 (29-35); req_p99_us: 8720 (8560-8816); avg_rps: 342.6 (341.3-346.1); energy_pkg_J: 328.5 (327.25-328.89)

### sched=lavd, cfg=performance (n=10)
  wake_p99_us: 39 (31-56); req_p99_us: 8944 (8848-9040); avg_rps: 338.6 (336.03-340.2); energy_pkg_J: 328.3 (327-328.82)

### sched=lavd, cfg=powersave (n=10)
  wake_p99_us: 37.5 (31-51); req_p99_us: 8880 (8784-9072); avg_rps: 340.9 (337.67-342.2); energy_pkg_J: 328.3 (326.59-328.96)

### sched=p2dq, cfg=deadline (n=10)
  wake_p99_us: 2000 (1998-2002); req_p99_us: 1.038e+04 (10128-10640); avg_rps: 245 (243.63-245.5); energy_pkg_J: 328.3 (327.71-328.8)

### sched=p2dq, cfg=default (n=10)
  wake_p99_us: 1994 (1982-1998); req_p99_us: 1.267e+04 (12400-12944); avg_rps: 233.4 (230.3-236.4); energy_pkg_J: 328.1 (327.52-328.85)

## perfbench_summary.csv (40 rows)

### sched=cosmos, cfg=default, hogs=0 (n=5)
  usecs_per_op: 2.72 (2.664-2.84); ops_per_sec: 3.676e+05 (352073-375432)

### sched=eevdf, cfg=default, hogs=0 (n=5)
  usecs_per_op: 1.653 (1.616-1.747); ops_per_sec: 6.051e+05 (572411-618751)

### sched=eevdf, cfg=default, hogs=12 (n=5)
  usecs_per_op: 4.315 (4.234-4.575); ops_per_sec: 2.318e+05 (218574-236192)

### sched=lavd, cfg=default, hogs=0 (n=5)
  usecs_per_op: 1.453 (1.381-1.462); ops_per_sec: 6.883e+05 (683765-724231)

### sched=p2dq, cfg=deadline, hogs=0 (n=5)
  usecs_per_op: 1.054 (1.02-1.097); ops_per_sec: 9.485e+05 (911173-980450)

### sched=p2dq, cfg=default, hogs=0 (n=5)
  usecs_per_op: 1.07 (1.041-1.095); ops_per_sec: 9.343e+05 (913048-960445)

### sched=rusty, cfg=default, hogs=0 (n=5)
  usecs_per_op: 3.878 (2.424-4.013); ops_per_sec: 2.579e+05 (249193-412515)

### sched=rusty, cfg=nolb, hogs=0 (n=5)
  usecs_per_op: 4.003 (3.606-4.043); ops_per_sec: 2.498e+05 (247351-277281)

## npb_summary.csv (50 rows)

### sched=cosmos, cfg=default, ranks=4 (n=5)
  time_s: 11.58 (11.56-11.62); mops_total: 1.454e+04 (14487.8-14560.1); mops_per_process: 3634 (3621.94-3640.04)

### sched=cosmos, cfg=default, ranks=9 (n=5)
  time_s: 6.82 (6.81-6.82); mops_total: 2.468e+04 (24672.4-24696.1); mops_per_process: 2742 (2741.38-2744.01)

### sched=eevdf, cfg=default, ranks=4 (n=5)
  time_s: 11.58 (11.56-11.58); mops_total: 1.453e+04 (14533.1-14551.6); mops_per_process: 3634 (3633.28-3637.9)

### sched=eevdf, cfg=default, ranks=9 (n=5)
  time_s: 6.81 (6.75-6.81); mops_total: 2.47e+04 (24693.9-24938.6); mops_per_process: 2744 (2743.76-2770.95)

### sched=p2dq, cfg=deadline, ranks=4 (n=5)
  time_s: 11.58 (11.56-11.63); mops_total: 1.454e+04 (14468-14557.2); mops_per_process: 3634 (3617-3639.29)

### sched=p2dq, cfg=deadline, ranks=9 (n=5)
  time_s: 6.82 (6.81-6.86); mops_total: 2.469e+04 (24541-24697.2); mops_per_process: 2743 (2726.78-2744.13)

### sched=p2dq, cfg=default, ranks=4 (n=5)
  time_s: 11.58 (11.56-11.61); mops_total: 1.453e+04 (14499.3-14562.2); mops_per_process: 3633 (3624.82-3640.55)

### sched=p2dq, cfg=default, ranks=9 (n=5)
  time_s: 6.81 (6.8-6.82); mops_total: 2.472e+04 (24664-24742.8); mops_per_process: 2746 (2740.45-2749.2)

### sched=rusty, cfg=default, ranks=4 (n=5)
  time_s: 11.59 (11.58-11.6); mops_total: 1.452e+04 (14509.9-14535.8); mops_per_process: 3631 (3627.46-3633.94)

### sched=rusty, cfg=default, ranks=9 (n=5)
  time_s: 6.82 (6.81-6.82); mops_total: 2.468e+04 (24671.1-24701.8); mops_per_process: 2742 (2741.23-2744.64)

## cosmos_summary.csv (20 rows)

### sched=cosmos, cfg=default, mode=glmark (n=9)
  frame_p99_ms: 1.014 (0.774-1.067); fps: 986 (938-1292); gpu_idle_samples: 0 (0-0); gpu_samples: 0 (0-0)

### sched=eevdf, cfg=default, mode=glmark (n=11)
  frame_p99_ms: 0.183 (0.181-0.185); fps: 5468 (5404-5533); gpu_idle_samples: 0 (0-0); gpu_samples: 0 (0-0)

