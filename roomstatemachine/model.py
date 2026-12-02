"""Canonical room state machine model.

The model is the single source of truth used by the BPMN generator, the
diagram renderers, the validator and the permission-matrix builder.
"""

# --- 8 room states (AC1) -------------------------------------------------
STATES = [
    ("VACANT", "空置可租"),
    ("RESERVED", "预留"),
    ("SIGNED_PENDING_MOVEIN", "已签约待入驻"),
    ("LEASED", "在租"),
    ("EXPIRING", "即将到期"),
    ("MOVING_OUT", "退租中"),
    ("MAINTENANCE", "维修停用"),
    ("NOT_RENTABLE", "不可租"),
]
STATE_CODE = {code: code for code, _ in STATES}
STATE_LABEL = {code: label for code, label in STATES}

# --- 6 job roles / swimlanes (AC4) --------------------------------------
ROLES = [
    ("investment", "招商"),
    ("member_manager", "会员经理"),
    ("front_desk", "前台"),
    ("operations", "运营"),
    ("finance", "财务"),
    ("platform", "会员空间平台"),
]
ROLE_NAME = {rid: name for rid, name in ROLES}
PLATFORM_ROLE = "platform"

# --- transitions --------------------------------------------------------
# id, from, to, trigger event name, trigger_type (manual|timer),
# roles (role ids allowed), system_auto flag, short note.
TRANSITIONS = [
    dict(id="T1", frm="VACANT", to="RESERVED", trigger="招商申请预留",
         trigger_type="manual", roles=["investment"], system_auto=False,
         note="同一房间同一时段仅允许一个有效预留，冲突按申请先后，招商主管裁定"),
    dict(id="T2", frm="RESERVED", to="VACANT", trigger="预留到期自动释放",
         trigger_type="timer", roles=["platform"], system_auto=True,
         note="预留最长 7 天，定时事件触发"),
    dict(id="T3", frm="RESERVED", to="SIGNED_PENDING_MOVEIN", trigger="签约确认",
         trigger_type="manual", roles=["member_manager", "finance"], system_auto=False,
         note="合同签署并收款确认后进入已签约待入驻"),
    dict(id="T4", frm="SIGNED_PENDING_MOVEIN", to="LEASED", trigger="完成入驻",
         trigger_type="manual", roles=["front_desk"], system_auto=False,
         note="前台核验交付钥匙/门禁后确认入驻"),
    dict(id="T5", frm="LEASED", to="EXPIRING", trigger="合同到期前 90 天自动标记",
         trigger_type="timer", roles=["platform"], system_auto=True,
         note="到期前 90 天由平台定时事件自动标记"),
    dict(id="T6", frm="EXPIRING", to="LEASED", trigger="续约确认",
         trigger_type="manual", roles=["member_manager"], system_auto=False,
         note="续约合同生效后回到在租"),
    dict(id="T7", frm="LEASED", to="MOVING_OUT", trigger="退租申请提交",
         trigger_type="manual", roles=["member_manager", "front_desk"], system_auto=False,
         note="会员经理受理退租申请"),
    dict(id="T8", frm="EXPIRING", to="MOVING_OUT", trigger="退租申请提交",
         trigger_type="manual", roles=["member_manager", "front_desk"], system_auto=False,
         note="即将到期房间也可直接发起退租"),
    dict(id="T9", frm="MOVING_OUT", to="VACANT", trigger="验房完成恢复空置可租",
         trigger_type="manual", roles=["operations", "front_desk"], system_auto=False,
         note="验房通过后房间回到空置可租"),
    dict(id="T10", frm="VACANT", to="MAINTENANCE", trigger="运营报修",
         trigger_type="manual", roles=["operations"], system_auto=False,
         note="记录变更前状态"),
    dict(id="T11", frm="RESERVED", to="MAINTENANCE", trigger="运营报修",
         trigger_type="manual", roles=["operations"], system_auto=False,
         note="记录变更前状态"),
    dict(id="T12", frm="SIGNED_PENDING_MOVEIN", to="MAINTENANCE", trigger="运营报修",
         trigger_type="manual", roles=["operations"], system_auto=False,
         note="记录变更前状态"),
    dict(id="T13", frm="LEASED", to="MAINTENANCE", trigger="运营报修",
         trigger_type="manual", roles=["operations"], system_auto=False,
         note="记录变更前状态"),
    dict(id="T14", frm="EXPIRING", to="MAINTENANCE", trigger="运营报修",
         trigger_type="manual", roles=["operations"], system_auto=False,
         note="记录变更前状态"),
    dict(id="T15", frm="NOT_RENTABLE", to="MAINTENANCE", trigger="运营报修",
         trigger_type="manual", roles=["operations"], system_auto=False,
         note="记录变更前状态"),
    dict(id="T16", frm="MAINTENANCE", to="VACANT", trigger="维修完成恢复变更前状态",
         trigger_type="manual", roles=["operations"], system_auto=False,
         note="携带变更前状态=空置可租，恢复原状态"),
    dict(id="T17", frm="MAINTENANCE", to="RESERVED", trigger="维修完成恢复变更前状态",
         trigger_type="manual", roles=["operations"], system_auto=False,
         note="携带变更前状态=预留，恢复原状态"),
    dict(id="T18", frm="MAINTENANCE", to="SIGNED_PENDING_MOVEIN", trigger="维修完成恢复变更前状态",
         trigger_type="manual", roles=["operations"], system_auto=False,
         note="携带变更前状态=已签约待入驻，恢复原状态"),
    dict(id="T19", frm="MAINTENANCE", to="LEASED", trigger="维修完成恢复变更前状态",
         trigger_type="manual", roles=["operations"], system_auto=False,
         note="携带变更前状态=在租，恢复原状态"),
    dict(id="T20", frm="MAINTENANCE", to="EXPIRING", trigger="维修完成恢复变更前状态",
         trigger_type="manual", roles=["operations"], system_auto=False,
         note="携带变更前状态=即将到期，恢复原状态"),
    dict(id="T21", frm="MAINTENANCE", to="NOT_RENTABLE", trigger="维修完成恢复变更前状态",
         trigger_type="manual", roles=["operations"], system_auto=False,
         note="携带变更前状态=不可租，恢复原状态"),
    dict(id="T22", frm="VACANT", to="NOT_RENTABLE", trigger="设为不可租",
         trigger_type="manual", roles=["operations", "investment"], system_auto=False,
         note="自用或转为仓储等"),
    dict(id="T23", frm="NOT_RENTABLE", to="VACANT", trigger="恢复可租",
         trigger_type="manual", roles=["operations", "investment"], system_auto=False,
         note="自用/仓储释放后恢复可租"),
]

# --- change log fields (requirement: 变更日志字段) ----------------------
CHANGE_LOG_FIELDS = [
    ("room_no", "房间编号", "string", "房间/工位唯一编号"),
    ("from_state", "变更前状态", "enum(8)", "8 个房态之一"),
    ("to_state", "变更后状态", "enum(8)", "8 个房态之一"),
    ("reason", "原因", "text", "变更原因说明"),
    ("related_ref", "关联合同或工单", "string", "合同号或维修/退租工单号"),
    ("role", "操作岗位", "enum(6)|system", "6 个岗位之一，或系统自动"),
    ("changed_at", "时间", "datetime", "变更发生的时刻"),
]

# --- expected acceptance values (expected side of ac-states.log) -------
EXPECTED = {
    "state_count": 8,
    "role_count": 6,
    "timer_count": 2,
    "parallel_gateways": 6,
    "parallel_scenarios": 3,
    "change_log_fields": 7,
    "trigger_coverage": "1.0",
}


def system_auto_transitions():
    return [t for t in TRANSITIONS if t["system_auto"]]


def legal_pairs():
    """Set of (from, to) pairs that have at least one legal transition."""
    return {(t["frm"], t["to"]) for t in TRANSITIONS}


def _roles_label(roles):
    return "、".join(ROLE_NAME[r] for r in roles)


def permission_matrix():
    """Return {from_code: {to_code: cell}} for the full 8x8 matrix.

    cell is '禁止' when no legal transition exists; otherwise the comma list of
    roles (system-auto transitions additionally carry a 系统自动 marker).
    """
    by_pair = {}
    for t in TRANSITIONS:
        by_pair.setdefault((t["frm"], t["to"]), []).append(t)
    matrix = {}
    for frm, _ in STATES:
        row = {}
        for to, _ in STATES:
            if frm == to:
                row[to] = "—"
                continue
            ts = by_pair.get((frm, to))
            if not ts:
                row[to] = "禁止"
            elif any(t["system_auto"] for t in ts):
                row[to] = "系统自动（" + _roles_label(ts[0]["roles"]) + "）"
            else:
                row[to] = _roles_label(ts[0]["roles"])
        matrix[frm] = row
    return matrix


def illegal_pairs():
    """All ordered pairs (from,to) with frm != to and no legal transition."""
    legal = legal_pairs()
    return [(frm, to) for frm, _ in STATES for to, _ in STATES
            if frm != to and (frm, to) not in legal]
