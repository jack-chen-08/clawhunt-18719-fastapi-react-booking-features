"""固定种子数据（虚构宠物/主人/医生/项目/预约/流水，无真实 PII；种子号 20261223）。

基准日 TODAY = 2026-12-23；预约号 AP-20261223-001..012、流水号 FE-20261223-001..003。
"""

TODAY_COMPACT = "20261223"

PETS = [
    {"id": "P-01", "name": "豆包", "species": "DOG", "ownerName": "老周", "ownerPhone": "138-0000-0001", "noShowCount": 0},
    {"id": "P-02", "name": "芝麻", "species": "CAT", "ownerName": "陈晓", "ownerPhone": "138-0000-0002", "noShowCount": 1},
    {"id": "P-03", "name": "阿福", "species": "DOG", "ownerName": "林岚", "ownerPhone": "138-0000-0003", "noShowCount": 0},
    {"id": "P-04", "name": "汤圆", "species": "CAT", "ownerName": "苏珊", "ownerPhone": "138-0000-0004", "noShowCount": 0},
    {"id": "P-05", "name": "布丁", "species": "EXOTIC", "ownerName": "何川", "ownerPhone": "138-0000-0005", "noShowCount": 2},
    {"id": "P-06", "name": "可乐", "species": "DOG", "ownerName": "郑楠", "ownerPhone": "138-0000-0006", "noShowCount": 0},
    {"id": "P-07", "name": "雪球", "species": "CAT", "ownerName": "高远", "ownerPhone": "138-0000-0007", "noShowCount": 3},
    {"id": "P-08", "name": "奶昔", "species": "EXOTIC", "ownerName": "白露", "ownerPhone": "138-0000-0008", "noShowCount": 1},
    {"id": "P-09", "name": "元宝", "species": "DOG", "ownerName": "罗一鸣", "ownerPhone": "138-0000-0009", "noShowCount": 0},
    {"id": "P-10", "name": "麻薯", "species": "CAT", "ownerName": "温予", "ownerPhone": "138-0000-0010", "noShowCount": 0},
    {"id": "P-11", "name": "团子", "species": "EXOTIC", "ownerName": "秦岭", "ownerPhone": "138-0000-0011", "noShowCount": 0},
    {"id": "P-12", "name": "饼干", "species": "DOG", "ownerName": "江浔", "ownerPhone": "138-0000-0012", "noShowCount": 3},
    {"id": "P-13", "name": "阿黄", "species": "DOG", "ownerName": "冯野", "ownerPhone": "138-0000-0013", "noShowCount": 0},
    {"id": "P-14", "name": "栗子", "species": "CAT", "ownerName": "池砚", "ownerPhone": "138-0000-0014", "noShowCount": 1},
    {"id": "P-15", "name": "小满", "species": "EXOTIC", "ownerName": "齐樾", "ownerPhone": "138-0000-0015", "noShowCount": 0},
    {"id": "P-16", "name": "黑豆", "species": "DOG", "ownerName": "云舒", "ownerPhone": "138-0000-0016", "noShowCount": 0},
]

VETS = [
    {"id": "V-01", "name": "林清", "specialty": "内科"},
    {"id": "V-02", "name": "何凝", "specialty": "外科"},
    {"id": "V-03", "name": "宋黎", "specialty": "皮肤"},
    {"id": "V-04", "name": "韦朗", "specialty": "影像"},
    {"id": "V-05", "name": "秦桦", "specialty": "预防保健"},
]

ITEMS = [
    {"code": "CONSULT", "name": "门诊诊查", "priceCents": 2000},
    {"code": "VACCINE-CORE", "name": "核心疫苗", "priceCents": 4800},
    {"code": "VACCINE-RABIES", "name": "狂犬疫苗", "priceCents": 3200},
    {"code": "DEWORM", "name": "体内驱虫", "priceCents": 1800},
    {"code": "BLOOD-CBC", "name": "血常规", "priceCents": 6450},
    {"code": "XRAY", "name": "X 光片", "priceCents": 12000},
    {"code": "US", "name": "腹部超声", "priceCents": 15000},
    {"code": "SURGERY-MINOR", "name": "门诊小手术", "priceCents": 38000},
    {"code": "DENTAL", "name": "口腔洁治", "priceCents": 26000},
    {"code": "IV-FLUID", "name": "静脉输液", "priceCents": 4500},
]

ITEM_PRICE = {i["code"]: i["priceCents"] for i in ITEMS}
ITEM_NAME = {i["code"]: i["name"] for i in ITEMS}

APPOINTMENTS = [
    {"id": "AP-20261223-001", "petId": "P-01", "vetId": "V-01", "date": "2026-12-23", "startMin": 540, "type": "CONSULT", "status": "done"},
    {"id": "AP-20261223-002", "petId": "P-02", "vetId": "V-02", "date": "2026-12-23", "startMin": 600, "type": "VACCINE", "status": "done"},
    {"id": "AP-20261223-003", "petId": "P-03", "vetId": "V-01", "date": "2026-12-23", "startMin": 660, "type": "VACCINE", "status": "done"},
    {"id": "AP-20261223-004", "petId": "P-04", "vetId": "V-05", "date": "2026-12-23", "startMin": 720, "type": "CONSULT", "status": "checked-in"},
    {"id": "AP-20261223-005", "petId": "P-05", "vetId": "V-01", "date": "2026-12-23", "startMin": 840, "type": "CONSULT", "status": "booked"},
    {"id": "AP-20261223-006", "petId": "P-07", "vetId": "V-03", "date": "2026-12-23", "startMin": 900, "type": "CONSULT", "status": "no-show"},
    {"id": "AP-20261223-007", "petId": "P-06", "vetId": "V-04", "date": "2026-12-23", "startMin": 1200, "type": "CONSULT", "status": "booked"},
    {"id": "AP-20261223-008", "petId": "P-08", "vetId": "V-01", "date": "2026-12-24", "startMin": 540, "type": "VACCINE", "status": "cancelled"},
    {"id": "AP-20261223-009", "petId": "P-10", "vetId": "V-02", "date": "2026-12-24", "startMin": 900, "type": "SURGERY", "status": "booked"},
    {"id": "AP-20261223-010", "petId": "P-11", "vetId": "V-05", "date": "2026-12-25", "startMin": 1020, "type": "CONSULT", "status": "booked"},
    {"id": "AP-20261223-011", "petId": "P-13", "vetId": "V-04", "date": "2026-12-26", "startMin": 600, "type": "CONSULT", "status": "booked"},
    {"id": "AP-20261223-012", "petId": "P-05", "vetId": "V-01", "date": "2026-12-27", "startMin": 960, "type": "CONSULT", "status": "booked"},
]


def _line(code, qty):
    return {"code": code, "name": ITEM_NAME[code], "qty": qty,
            "unitPriceCents": ITEM_PRICE[code], "lineAmountCents": ITEM_PRICE[code] * qty}


FEES = [
    {"billId": "FE-20261223-001", "appointmentId": "AP-20261223-001", "petId": "P-01", "date": "2026-12-23",
     "items": [_line("XRAY", 2), _line("US", 1), _line("BLOOD-CBC", 1), _line("IV-FLUID", 1)],
     "lineAmountCents": 49950, "packageUsed": False, "packageSavingCents": 0,
     "consultFeeCents": 2000, "nightSurchargeCents": 0, "grossCents": 51950,
     "tierRatePct": 0, "tierDiscountCents": 0, "extraDiscountCents": 0, "discountCents": 0,
     "netCents": 51950, "status": "settled", "settledOn": "2026-12-23"},
    {"billId": "FE-20261223-002", "appointmentId": "AP-20261223-003", "petId": "P-03", "date": "2026-12-23",
     "items": [_line("SURGERY-MINOR", 2), _line("XRAY", 2), _line("US", 3), _line("BLOOD-CBC", 2),
               _line("DENTAL", 1), _line("IV-FLUID", 2), _line("VACCINE-CORE", 2), _line("CONSULT", 2)],
     "lineAmountCents": 206500, "packageUsed": False, "packageSavingCents": 0,
     "consultFeeCents": 1500, "nightSurchargeCents": 0, "grossCents": 208000,
     "tierRatePct": 0, "tierDiscountCents": 0, "extraDiscountCents": 0, "discountCents": 0,
     "netCents": 208000, "status": "settled", "settledOn": "2026-12-23"},
    {"billId": "FE-20261223-003", "appointmentId": "AP-20261223-002", "petId": "P-02", "date": "2026-12-23",
     "items": [_line("CONSULT", 1), _line("DEWORM", 1), _line("VACCINE-RABIES", 1)],
     "lineAmountCents": 7000, "packageUsed": False, "packageSavingCents": 0,
     "consultFeeCents": 1500, "nightSurchargeCents": 0, "grossCents": 8500,
     "tierRatePct": 0, "tierDiscountCents": 0, "extraDiscountCents": 0, "discountCents": 0,
     "netCents": 8500, "status": "settled", "settledOn": "2026-12-23"},
]
