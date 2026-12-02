# 变更日志字段说明

| 字段 | 中文名 | 类型 | 说明 |
| --- | --- | --- | --- |
| room_no | 房间编号 | string | 房间/工位唯一编号 |
| from_state | 变更前状态 | enum(8) | 8 个房态之一 |
| to_state | 变更后状态 | enum(8) | 8 个房态之一 |
| reason | 原因 | text | 变更原因说明 |
| related_ref | 关联合同或工单 | string | 合同号或维修/退租工单号 |
| role | 操作岗位 | enum(6)|system | 6 个岗位之一，或系统自动 |
| changed_at | 时间 | datetime | 变更发生的时刻 |
