"""Mock data generator for PACS report review system."""

import json
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any

# Report templates for different modalities and body parts
REPORT_TEMPLATES = {
    "CT_BRAIN": {
        "modality": "CT",
        "template_type": "brain",
        "description": """CT平扫显示：脑实质内未见明显异常密度影。脑室系统正常形态，脑池、脑沟未见增宽。中线结构居中。颅骨未见骨折。""",
        "conclusion": "颅脑CT平扫未见明确异常。",
    },
    "CT_BRAIN_WITH_FINDING": {
        "modality": "CT",
        "template_type": "brain",
        "description": """CT平扫显示：右侧基底节区可见一类圆形低密度影，边界模糊，直径约8mm。脑室系统正常形态，脑池、脑沟未见增宽。中线结构居中。颅骨未见骨折。""",
        "conclusion": "右侧基底节区陈旧性腔隙性脑梗死。",
    },
    "CT_CHEST": {
        "modality": "CT",
        "template_type": "chest",
        "description": """胸CT平扫显示：双肺纹理清晰，双肺未见明显异常密度影。纵隔内未见肿大淋巴结。心脏形态正常。主肺动脉干未见增宽。胸廓骨质未见异常。""",
        "conclusion": "胸部CT平扫未见明确异常。",
    },
    "CT_CHEST_WITH_NODULE": {
        "modality": "CT",
        "template_type": "chest",
        "description": """胸CT平扫显示：左肺上叶可见一枚磨玻璃密度小结节，边界清楚，直径约6mm，余双肺未见明显异常密度影。纵隔内未见肿大淋巴结。心脏形态正常。""",
        "conclusion": "左肺上叶小结节，建议定期随访。",
    },
    "CT_ABDOMEN": {
        "modality": "CT",
        "template_type": "abdomen",
        "description": """腹部CT平扫显示：肝实质内未见异常密度影，肝脏形态正常。胆囊形态正常，壁不增厚。脾脏形态正常。胰腺形态正常，未见异常密度影。双肾形态正常，未见结石或占位。腹膜后未见肿大淋巴结。""",
        "conclusion": "腹部CT平扫未见明确异常。",
    },
    "CT_ABDOMEN_WITH_STONE": {
        "modality": "CT",
        "template_type": "abdomen",
        "description": """腹部CT平扫显示：右肾可见一枚高密度影，大小约6mm，边缘锐利，后方伴伪影。余腹部脏器未见明显异常。腹膜后未见肿大淋巴结。""",
        "conclusion": "右肾结石。",
    },
    "MR_SPINE": {
        "modality": "MR",
        "template_type": "spine",
        "description": """腰椎MRI平扫显示：L3-L4、L4-L5椎间盘信号正常，未见突出。硬膜囊未见受压。椎管内未见狭窄。脊髓形态正常，未见异常信号。椎体形态正常。""",
        "conclusion": "腰椎MRI平扫未见明确异常。",
    },
    "MR_SPINE_WITH_HERNIA": {
        "modality": "MR",
        "template_type": "spine",
        "description": """腰椎MRI平扫显示：L4-L5椎间盘向后突出，压迫硬膜囊，神经根未见明显受压。L3-L4椎间盘信号正常。椎管未见狭窄。椎体形态正常。""",
        "conclusion": "L4-L5椎间盘突出。",
    },
    "DR_CHEST": {
        "modality": "DR",
        "template_type": "chest",
        "description": """胸部正侧位片显示：双肺纹理清晰，双肺透亮度正常，未见明显浸润性病变。心脏形态正常。纵隔居中。膈面光滑，双肋膈角锐利。""",
        "conclusion": "胸部正侧位片未见明确异常。",
    },
    "DR_CHEST_WITH_PNEUMONIA": {
        "modality": "DR",
        "template_type": "chest",
        "description": """胸部正侧位片显示：右下肺野可见斑片状模糊影，边界不清，余双肺纹理清晰。心脏形态正常。纵隔居中。膈面光滑，双肋膈角锐利。""",
        "conclusion": "右下肺炎症。",
    },
}

# Doctors metadata
JUNIOR_DOCTORS = [
    {"doctor_id": "D001", "name": "李明", "department": "影像科", "level": "住院医师"},
    {"doctor_id": "D002", "name": "王芳", "department": "影像科", "level": "住院医师"},
    {"doctor_id": "D003", "name": "张伟", "department": "影像科", "level": "主治医师"},
    {"doctor_id": "D004", "name": "刘静", "department": "影像科", "level": "住院医师"},
    {"doctor_id": "D005", "name": "陈刚", "department": "影像科", "level": "住院医师"},
]

SENIOR_DOCTORS = [
    {"doctor_id": "S001", "name": "周主任", "department": "影像科", "level": "主任医师"},
    {"doctor_id": "S002", "name": "吴副主任", "department": "影像科", "level": "副主任医师"},
    {"doctor_id": "S003", "name": "郑主任", "department": "影像科", "level": "主任医师"},
]

# Omission scenarios - findings missed by junior doctors
OMISSION_SCENARIOS = [
    {
        "original_desc": "CT平扫显示：脑实质内未见明显异常密度影。脑室系统正常形态，脑池、脑沟未见增宽。中线结构居中。颅骨未见骨折。",
        "original_conclusion": "颅脑CT平扫未见明确异常。",
        "missing_finding": "左侧颞叶可见一类圆形低密度影，边界模糊，直径约12mm",
        "revised_desc": "CT平扫显示：脑实质内未见明显异常密度影。左侧颞叶可见一类圆形低密度影，边界模糊，直径约12mm。脑室系统正常形态，脑池、脑沟未见增宽。中线结构居中。颅骨未见骨折。",
        "revised_conclusion": "左侧颞叶低密度影，建议进一步MRI检查除外占位性病变。",
        "severity": "high",
        "category": "omission",
    },
    {
        "original_desc": "胸CT平扫显示：双肺纹理清晰，双肺未见明显异常密度影。纵隔内未见肿大淋巴结。心脏形态正常。主肺动脉干未见增宽。胸廓骨质未见异常。",
        "original_conclusion": "胸部CT平扫未见明确异常。",
        "missing_finding": "右肺中叶可见一枚磨玻璃密度小结节，边界清楚，直径约5mm",
        "revised_desc": "胸CT平扫显示：双肺纹理清晰。右肺中叶可见一枚磨玻璃密度小结节，边界清楚，直径约5mm，余双肺未见明显异常密度影。纵隔内未见肿大淋巴结。心脏形态正常。",
        "revised_conclusion": "右肺中叶小结节，建议定期随访。",
        "severity": "medium",
        "category": "omission",
    },
    {
        "original_desc": "腹部CT平扫显示：肝实质内未见异常密度影，肝脏形态正常。胆囊形态正常，壁不增厚。脾脏形态正常。胰腺形态正常，未见异常密度影。双肾形态正常，未见结石或占位。腹膜后未见肿大淋巴结。",
        "original_conclusion": "腹部CT平扫未见明确异常。",
        "missing_finding": "脾脏可见一枚类圆形低密度影，直径约15mm，边界清楚",
        "revised_desc": "腹部CT平扫显示：肝实质内未见异常密度影，肝脏形态正常。脾脏可见一枚类圆形低密度影，直径约15mm，边界清楚。胆囊形态正常，壁不增厚。胰腺形态正常，未见异常密度影。双肾形态正常，未见结石或占位。腹膜后未见肿大淋巴结。",
        "revised_conclusion": "脾脏囊性占位，建议进一步检查。",
        "severity": "high",
        "category": "omission",
    },
    {
        "original_desc": "腰椎MRI平扫显示：L3-L4、L4-L5椎间盘信号正常，未见突出。硬膜囊未见受压。椎管内未见狭窄。脊髓形态正常，未见异常信号。椎体形态正常。",
        "original_conclusion": "腰椎MRI平扫未见明确异常。",
        "missing_finding": "L5-S1椎间盘向后突出，压迫硬膜囊",
        "revised_desc": "腰椎MRI平扫显示：L3-L4、L4-L5椎间盘信号正常，未见突出。L5-S1椎间盘向后突出，压迫硬膜囊。椎管内未见狭窄。脊髓形态正常，未见异常信号。椎体形态正常。",
        "revised_conclusion": "L5-S1椎间盘突出，建议保守治疗。",
        "severity": "medium",
        "category": "omission",
    },
    {
        "original_desc": "胸部正侧位片显示：双肺纹理清晰，双肺透亮度正常，未见明显浸润性病变。心脏形态正常。纵隔居中。膈面光滑，双肋膈角锐利。",
        "original_conclusion": "胸部正侧位片未见明确异常。",
        "missing_finding": "左上肺野可见一小斑片影，边界模糊",
        "revised_desc": "胸部正侧位片显示：双肺纹理清晰。左上肺野可见一小斑片影，边界模糊，余双肺透亮度正常，未见明显浸润性病变。心脏形态正常。纵隔居中。膈面光滑，双肋膈角锐利。",
        "revised_conclusion": "左上肺轻度炎症，建议抗炎治疗后复查。",
        "severity": "medium",
        "category": "omission",
    },
    {
        "original_desc": "胸CT平扫显示：双肺纹理清晰，双肺未见明显异常密度影。纵隔内未见肿大淋巴结。心脏形态正常。主肺动脉干未见增宽。胸廓骨质未见异常。",
        "original_conclusion": "胸部CT平扫未见明确异常。",
        "missing_finding": "主动脉弓部可见钙化斑块，管腔未见明显狭窄",
        "revised_desc": "胸CT平扫显示：双肺纹理清晰，双肺未见明显异常密度影。主动脉弓部可见钙化斑块，管腔未见明显狭窄。纵隔内未见肿大淋巴结。心脏形态正常。",
        "revised_conclusion": "主动脉弓部钙化斑块，建议血脂管理。",
        "severity": "low",
        "category": "omission",
    },
    {
        "original_desc": "颅脑CT平扫显示：脑实质内未见明显异常密度影。脑室系统正常形态，脑池、脑沟未见增宽。中线结构居中。颅骨未见骨折。",
        "original_conclusion": "颅脑CT平扫未见明确异常。",
        "missing_finding": "双侧基底节区可见多发点状低密度影，边界清楚",
        "revised_desc": "颅脑CT平扫显示：脑实质内未见明显异常密度影。双侧基底节区可见多发点状低密度影，边界清楚。脑室系统正常形态，脑池、脑沟未见增宽。中线结构居中。颅骨未见骨折。",
        "revised_conclusion": "双侧基底节区多发腔隙性脑梗死，建议神经内科随诊。",
        "severity": "high",
        "category": "omission",
    },
    {
        "original_desc": "腹部CT平扫显示：肝实质内未见异常密度影，肝脏形态正常。胆囊形态正常，壁不增厚。脾脏形态正常。胰腺形态正常，未见异常密度影。双肾形态正常，未见结石或占位。腹膜后未见肿大淋巴结。",
        "original_conclusion": "腹部CT平扫未见明确异常。",
        "missing_finding": "肝右叶可见一枚类圆形低密度影，直径约8mm",
        "revised_desc": "腹部CT平扫显示：肝右叶可见一枚类圆形低密度影，直径约8mm，肝实质内未见异常密度影，肝脏形态正常。胆囊形态正常，壁不增厚。脾脏形态正常。胰腺形态正常，未见异常密度影。双肾形态正常，未见结石或占位。腹膜后未见肿大淋巴结。",
        "revised_conclusion": "肝右叶小囊肿，建议定期复查。",
        "severity": "low",
        "category": "omission",
    },
    {
        "original_desc": "胸CT平扫显示：双肺纹理清晰，双肺未见明显异常密度影。纵隔内未见肿大淋巴结。心脏形态正常。主肺动脉干未见增宽。胸廓骨质未见异常。",
        "original_conclusion": "胸部CT平扫未见明确异常。",
        "missing_finding": "双侧肺门可见轻度肿大淋巴结，最大短径约10mm",
        "revised_desc": "胸CT平扫显示：双肺纹理清晰，双侧肺门可见轻度肿大淋巴结，最大短径约10mm，余双肺未见明显异常密度影。纵隔内未见明显肿大淋巴结。心脏形态正常。主肺动脉干未见增宽。胸廓骨质未见异常。",
        "revised_conclusion": "双侧肺门淋巴结肿大，建议进一步检查除外转移。",
        "severity": "high",
        "category": "omission",
    },
    {
        "original_desc": "腰椎MRI平扫显示：L3-L4、L4-L5椎间盘信号正常，未见突出。硬膜囊未见受压。椎管内未见狭窄。脊髓形态正常，未见异常信号。椎体形态正常。",
        "original_conclusion": "腰椎MRI平扫未见明确异常。",
        "missing_finding": "L2椎体可见片状异常信号，T1WI低信号，T2WI高信号",
        "revised_desc": "腰椎MRI平扫显示：L2椎体可见片状异常信号，T1WI低信号，T2WI高信号。L3-L4、L4-L5椎间盘信号正常，未见突出。硬膜囊未见受压。椎管内未见狭窄。脊髓形态正常，未见异常信号。",
        "revised_conclusion": "L2椎体异常信号，建议进一步检查除外血管瘤或感染。",
        "severity": "medium",
        "category": "omission",
    },
]

# Contradiction scenarios - description and conclusion don't match
CONTRADICTION_SCENARIOS = [
    {
        "original_desc": "颅脑CT平扫显示：右侧颞叶可见一类圆形高密度影，边界清楚，周围可见水肿带。脑室系统受压变形，中线结构向左偏移约5mm。颅骨未见骨折。",
        "original_conclusion": "颅脑CT平扫未见明确异常。",
        "contradiction": "描述提到右侧颞叶高密度影伴水肿，中线偏移，但结论为未见异常",
        "revised_desc": "颅脑CT平扫显示：右侧颞叶可见一类圆形高密度影，边界清楚，周围可见水肿带。脑室系统受压变形，中线结构向左偏移约5mm。颅骨未见骨折。",
        "revised_conclusion": "右侧颞叶脑出血，建议神经外科就诊。",
        "severity": "critical",
        "category": "contradiction",
    },
    {
        "original_desc": "胸CT平扫显示：左肺下叶可见一大片状实变影，密度均匀，支气管充气征阳性。余双肺纹理清晰。纵隔内未见肿大淋巴结。心脏形态正常。",
        "original_conclusion": "胸部CT平扫未见明确异常。",
        "contradiction": "描述明确提到左肺下叶实变影，但结论为未见异常",
        "revised_desc": "胸CT平扫显示：左肺下叶可见一大片状实变影，密度均匀，支气管充气征阳性。余双肺纹理清晰。纵隔内未见肿大淋巴结。心脏形态正常。",
        "revised_conclusion": "左肺下叶炎症，建议抗炎治疗后复查。",
        "severity": "high",
        "category": "contradiction",
    },
    {
        "original_desc": "腹部CT平扫显示：肝脏体积增大，肝裂增宽，表面呈波浪状。脾脏体积增大，约6个肋单元。腹水征阳性。门静脉增宽。",
        "original_conclusion": "腹部CT平扫未见明确异常。",
        "contradiction": "描述提到肝脾增大、腹水、门静脉增宽等多处异常，结论为未见异常",
        "revised_desc": "腹部CT平扫显示：肝脏体积增大，肝裂增宽，表面呈波浪状。脾脏体积增大，约6个肋单元。腹水征阳性。门静脉增宽。",
        "revised_conclusion": "肝硬化伴门静脉高压，建议消化科随诊。",
        "severity": "critical",
        "category": "contradiction",
    },
    {
        "original_desc": "颅脑CT平扫显示：桥池、脚间池、环池、四叠体池可见高密度影填充，脑干受压。两侧侧脑室可见扩大。第三脑室可见扩大。",
        "original_conclusion": "颅脑CT平扫未见明确异常。",
        "contradiction": "描述提到多处脑池高密度影填充、脑干受压、脑室扩大，结论为未见异常",
        "revised_desc": "颅脑CT平扫显示：桥池、脚间池、环池、四叠体池可见高密度影填充，脑干受压。两侧侧脑室可见扩大。第三脑室可见扩大。",
        "revised_conclusion": "脑干及蛛网膜下腔出血，脑积水，建议神经外科急诊。",
        "severity": "critical",
        "category": "contradiction",
    },
    {
        "original_desc": "胸CT平扫显示：右肺门区可见一团块状软组织密度影，边缘分叶状，最大径约45mm。右肺上叶支气管狭窄。余双肺未见明显异常。纵隔淋巴结肿大。",
        "original_conclusion": "右肺门区陈旧性病变。",
        "contradiction": "描述提到右肺门肿块、分叶状、支气管狭窄、纵隔淋巴结肿大，结论为陈旧性病变",
        "revised_desc": "胸CT平扫显示：右肺门区可见一团块状软组织密度影，边缘分叶状，最大径约45mm。右肺上叶支气管狭窄。余双肺未见明显异常。纵隔淋巴结肿大。",
        "revised_conclusion": "右肺门占位，建议支气管镜检查除外恶性肿瘤。",
        "severity": "critical",
        "category": "contradiction",
    },
    {
        "original_desc": "腰椎MRI平扫显示：L3-L5椎体形态不规则，可见多发片状异常信号，T1WI低信号，T2WI高信号，增强扫描可见不均匀强化。椎旁软组织肿胀。",
        "original_conclusion": "腰椎退行性改变。",
        "contradiction": "描述提到椎体形态不规则、多发异常信号、增强不均匀强化、椎旁软组织肿胀，结论为退行性改变",
        "revised_desc": "腰椎MRI平扫显示：L3-L5椎体形态不规则，可见多发片状异常信号，T1WI低信号，T2WI高信号，增强扫描可见不均匀强化。椎旁软组织肿胀。",
        "revised_conclusion": "L3-L5椎体转移瘤可能，建议进一步检查。",
        "severity": "critical",
        "category": "contradiction",
    },
    {
        "original_desc": "腹部CT平扫显示：胰头部可见一枚类圆形肿块，直径约30mm，边界不清，胰管扩张。胆总管下端可见截断。肝脏可见多发大小不等低密度影。",
        "original_conclusion": "胰头部囊肿。",
        "contradiction": "描述提到胰头部肿块、胆总管截断、肝多发转移灶，结论为囊肿",
        "revised_desc": "腹部CT平扫显示：胰头部可见一枚类圆形肿块，直径约30mm，边界不清，胰管扩张。胆总管下端可见截断。肝脏可见多发大小不等低密度影。",
        "revised_conclusion": "胰头癌伴肝转移，建议肿瘤科就诊。",
        "severity": "critical",
        "category": "contradiction",
    },
    {
        "original_desc": "胸部正侧位片显示：右上肺野可见一大片状密度增高影，边界模糊，下缘呈弧形。左侧肋膈角变钝。余双肺纹理清晰。心脏形态正常。",
        "original_conclusion": "右上肺陈旧性结核灶。",
        "contradiction": "描述提到大片状影、边界模糊、肋膈角变钝，提示炎症或胸腔积液，结论为陈旧性结核",
        "revised_desc": "胸部正侧位片显示：右上肺野可见一大片状密度增高影，边界模糊，下缘呈弧形。左侧肋膈角变钝。余双肺纹理清晰。心脏形态正常。",
        "revised_conclusion": "右上肺炎症合并左侧胸腔积液，建议抗炎治疗后复查。",
        "severity": "high",
        "category": "contradiction",
    },
]

# Normal variant misreported as abnormal
NORMAL_VARIANT_SCENARIOS = [
    {
        "original_desc": "颅脑CT平扫显示：松果体可见一类圆形高密度影，边界清楚，直径约8mm，未见周围水肿。脑室系统正常形态，脑池、脑沟未见增宽。中线结构居中。",
        "original_conclusion": "松果体区肿瘤，建议MRI检查。",
        "variant_explanation": "松果体钙化是正常变异，直径小于10mm、无症状、无周围水肿的钙化无需处理",
        "revised_desc": "颅脑CT平扫显示：松果体可见一类圆形高密度影，边界清楚，直径约8mm，未见周围水肿。脑室系统正常形态，脑池、脑沟未见增宽。中线结构居中。",
        "revised_conclusion": "松果体钙化，属正常变异，无需特殊处理。",
        "severity": "low",
        "category": "normal_variant",
    },
    {
        "original_desc": "胸CT平扫显示：胸腺区可见一枚类圆形软组织密度影，边界清楚，直径约20mm。心脏形态正常。纵隔内未见肿大淋巴结。双肺纹理清晰。",
        "original_conclusion": "前纵隔占位，建议手术切除。",
        "variant_explanation": "胸腺退化不全或脂肪浸润是30-40岁人群的正常变异",
        "revised_desc": "胸CT平扫显示：胸腺区可见一枚类圆形软组织密度影，边界清楚，直径约20mm。心脏形态正常。纵隔内未见肿大淋巴结。双肺纹理清晰。",
        "revised_conclusion": "胸腺退化不全，属正常变异，建议年度复查。",
        "severity": "medium",
        "category": "normal_variant",
    },
    {
        "original_desc": "腹部CT平扫显示：右肾可见一枚类圆形低密度影，边界清楚，直径约12mm，CT值约5HU。余腹部脏器未见明显异常。",
        "original_conclusion": "右肾囊肿，建议外科处理。",
        "variant_explanation": "小于15mm的肾囊肿通常是单纯性囊肿，无症状可观察",
        "revised_desc": "腹部CT平扫显示：右肾可见一枚类圆形低密度影，边界清楚，直径约12mm，CT值约5HU。余腹部脏器未见明显异常。",
        "revised_conclusion": "右肾小囊肿（Bosniak I类），建议年度复查。",
        "severity": "low",
        "category": "normal_variant",
    },
    {
        "original_desc": "腰椎MRI平扫显示：L4椎体可见一个类圆形异常信号，T1WI低信号，T2WI高信号，边界清楚，大小约6mm。椎间盘信号正常。硬膜囊未见受压。",
        "original_conclusion": "L4椎体血管瘤，建议手术。",
        "variant_explanation": "小于10mm的椎体血管瘤是常见良性病变，无症状无需处理",
        "revised_desc": "腰椎MRI平扫显示：L4椎体可见一个类圆形异常信号，T1WI低信号，T2WI高信号，边界清楚，大小约6mm。椎间盘信号正常。硬膜囊未见受压。",
        "revised_conclusion": "L4椎体小血管瘤，属良性病变，建议定期复查。",
        "severity": "low",
        "category": "normal_variant",
    },
    {
        "original_desc": "颅脑CT平扫显示：透明隔间腔增宽，宽度约8mm，两侧侧脑室形态正常。中线结构居中。脑实质内未见异常密度影。",
        "original_conclusion": "透明隔囊肿，建议神经外科手术。",
        "variant_explanation": "透明隔间腔（cavum septum pellucidum）是正常解剖变异，无症状无需处理",
        "revised_desc": "颅脑CT平扫显示：透明隔间腔增宽，宽度约8mm，两侧侧脑室形态正常。中线结构居中。脑实质内未见异常密度影。",
        "revised_conclusion": "透明隔间腔，属正常解剖变异，无需特殊处理。",
        "severity": "low",
        "category": "normal_variant",
    },
]


def generate_patient_id(index: int) -> str:
    """Generate patient ID."""
    return f"P{index:06d}"


def generate_report_id(index: int, prefix: str = "RPT") -> str:
    """Generate report ID."""
    return f"{prefix}{index:05d}"


def generate_revision_time(report_time: datetime, hours_later: int = None) -> datetime:
    """Generate revision time based on report time."""
    if hours_later is None:
        hours_later = random.randint(2, 24)
    return report_time + timedelta(hours=hours_later)


def create_report(template: Dict[str, Any], doctor: Dict[str, Any],
                  report_id: str, patient_id: str, report_time: datetime,
                  scenario: Dict[str, Any] = None, is_revised: bool = False) -> Dict[str, Any]:
    """Create a report from template and scenario."""

    if scenario:
        if is_revised:
            description = scenario["revised_desc"]
            conclusion = scenario["revised_conclusion"]
        else:
            description = scenario["original_desc"]
            conclusion = scenario["original_conclusion"]
    else:
        description = template["description"]
        conclusion = template["conclusion"]

    report = {
        "report_id": report_id,
        "patient_id": patient_id,
        "doctor_id": doctor["doctor_id"],
        "doctor_name": doctor["name"],
        "report_time": report_time.isoformat(),
        "modality": template["modality"],
        "department": doctor["department"],
        "description": description,
        "conclusion": conclusion,
    }

    if scenario and is_revised:
        report["revision"] = scenario["revised_desc"]
        report["revision_time"] = generate_revision_time(report_time).isoformat()
        senior_doctor = random.choice(SENIOR_DOCTORS)
        report["revised_by"] = senior_doctor["doctor_id"]
        report["revised_by_name"] = senior_doctor["name"]
        report["status"] = "adopted"

    return report


def generate_mock_data(output_dir: str = "data") -> None:
    """Generate mock PACS report data with various scenarios."""
    Path(output_dir).mkdir(exist_ok=True)

    reports = []
    review_records = []

    # Generate reports with different scenarios
    report_counter = 1

    # Add omission scenarios (10)
    for i in range(10):
        scenario = random.choice(OMISSION_SCENARIOS)
        junior_doctor = random.choice(JUNIOR_DOCTORS)
        patient_id = generate_patient_id(report_counter)
        report_id = generate_report_id(report_counter)
        report_time = datetime.now() - timedelta(days=random.randint(1, 30))

        # Create original junior report
        original_report = create_report(
            {"modality": "CT", "description": scenario["original_desc"], "conclusion": scenario["original_conclusion"]},
            junior_doctor, report_id, patient_id, report_time, scenario, is_revised=False
        )
        original_report["status"] = "pending"
        original_report["category"] = "omission"
        original_report["severity"] = scenario["severity"]
        reports.append(original_report)

        # Create revised senior report
        revised_report = create_report(
            {"modality": "CT", "description": scenario["revised_desc"], "conclusion": scenario["revised_conclusion"]},
            junior_doctor, report_id, patient_id, report_time, scenario, is_revised=True
        )
        revised_report["status"] = "adopted"
        reports.append(revised_report)

        # Create review record
        senior_doctor = random.choice(SENIOR_DOCTORS)
        review_record = {
            "session_id": f"REV{report_counter:05d}",
            "report_id": report_id,
            "reviewer_id": senior_doctor["doctor_id"],
            "reviewer_name": senior_doctor["name"],
            "created_at": generate_revision_time(report_time).isoformat(),
            "decision": "adopted",
            "findings": [{
                "type": scenario["category"],
                "severity": scenario["severity"],
                "description": scenario.get("missing_finding", ""),
            }]
        }
        review_records.append(review_record)

        report_counter += 1

    # Add contradiction scenarios (8)
    for i in range(8):
        scenario = random.choice(CONTRADICTION_SCENARIOS)
        junior_doctor = random.choice(JUNIOR_DOCTORS)
        patient_id = generate_patient_id(report_counter)
        report_id = generate_report_id(report_counter)
        report_time = datetime.now() - timedelta(days=random.randint(1, 30))

        # Determine modality from description
        if "颅脑" in scenario["original_desc"]:
            template = {"modality": "CT", "description": "", "conclusion": ""}
        elif "胸" in scenario["original_desc"]:
            template = {"modality": "CT", "description": "", "conclusion": ""}
        elif "腹部" in scenario["original_desc"]:
            template = {"modality": "CT", "description": "", "conclusion": ""}
        elif "腰椎" in scenario["original_desc"]:
            template = {"modality": "MR", "description": "", "conclusion": ""}
        else:
            template = {"modality": "CT", "description": "", "conclusion": ""}

        # Create original junior report
        original_report = create_report(template, junior_doctor, report_id, patient_id, report_time, scenario, is_revised=False)
        original_report["status"] = "pending"
        original_report["category"] = "contradiction"
        original_report["severity"] = scenario["severity"]
        reports.append(original_report)

        # Create revised senior report
        revised_report = create_report(template, junior_doctor, report_id, patient_id, report_time, scenario, is_revised=True)
        revised_report["status"] = "adopted"
        reports.append(revised_report)

        # Create review record
        senior_doctor = random.choice(SENIOR_DOCTORS)
        review_record = {
            "session_id": f"REV{report_counter:05d}",
            "report_id": report_id,
            "reviewer_id": senior_doctor["doctor_id"],
            "reviewer_name": senior_doctor["name"],
            "created_at": generate_revision_time(report_time).isoformat(),
            "decision": "adopted",
            "findings": [{
                "type": scenario["category"],
                "severity": scenario["severity"],
                "description": scenario.get("contradiction", ""),
            }]
        }
        review_records.append(review_record)

        report_counter += 1

    # Add normal variant scenarios (5)
    for i in range(5):
        scenario = random.choice(NORMAL_VARIANT_SCENARIOS)
        junior_doctor = random.choice(JUNIOR_DOCTORS)
        patient_id = generate_patient_id(report_counter)
        report_id = generate_report_id(report_counter)
        report_time = datetime.now() - timedelta(days=random.randint(1, 30))

        # Determine modality from description
        if "颅脑" in scenario["original_desc"]:
            template = {"modality": "CT", "description": "", "conclusion": ""}
        elif "胸" in scenario["original_desc"]:
            template = {"modality": "CT", "description": "", "conclusion": ""}
        elif "腹部" in scenario["original_desc"]:
            template = {"modality": "CT", "description": "", "conclusion": ""}
        elif "腰椎" in scenario["original_desc"]:
            template = {"modality": "MR", "description": "", "conclusion": ""}
        else:
            template = {"modality": "CT", "description": "", "conclusion": ""}

        # Create original junior report (misdiagnosed as abnormal)
        original_report = create_report(template, junior_doctor, report_id, patient_id, report_time, scenario, is_revised=False)
        original_report["status"] = "pending"
        original_report["category"] = "normal_variant"
        original_report["severity"] = scenario["severity"]
        reports.append(original_report)

        # Create revised senior report (corrected)
        revised_report = create_report(template, junior_doctor, report_id, patient_id, report_time, scenario, is_revised=True)
        revised_report["status"] = "adopted"
        reports.append(revised_report)

        # Create review record
        senior_doctor = random.choice(SENIOR_DOCTORS)
        review_record = {
            "session_id": f"REV{report_counter:05d}",
            "report_id": report_id,
            "reviewer_id": senior_doctor["doctor_id"],
            "reviewer_name": senior_doctor["name"],
            "created_at": generate_revision_time(report_time).isoformat(),
            "decision": "adopted",
            "findings": [{
                "type": scenario["category"],
                "severity": scenario["severity"],
                "description": scenario.get("variant_explanation", ""),
            }]
        }
        review_records.append(review_record)

        report_counter += 1

    # Add some normal reports (no errors) for balance
    normal_templates = [
        REPORT_TEMPLATES["CT_BRAIN"],
        REPORT_TEMPLATES["CT_CHEST"],
        REPORT_TEMPLATES["CT_ABDOMEN"],
        REPORT_TEMPLATES["MR_SPINE"],
        REPORT_TEMPLATES["DR_CHEST"],
    ]

    for i in range(10):
        template = random.choice(normal_templates)
        junior_doctor = random.choice(JUNIOR_DOCTORS)
        patient_id = generate_patient_id(report_counter)
        report_id = generate_report_id(report_counter)
        report_time = datetime.now() - timedelta(days=random.randint(1, 30))

        report = create_report(template, junior_doctor, report_id, patient_id, report_time, scenario=None, is_revised=False)
        report["status"] = "adopted"
        report["category"] = "normal"
        report["severity"] = "none"
        reports.append(report)
        report_counter += 1

    # Shuffle reports to simulate realistic order
    random.shuffle(reports)

    # Write mock_reports.json
    reports_data = {
        "reports": reports,
        "metadata": {
            "total_reports": len(reports),
            "generated_at": datetime.now().isoformat(),
            "junior_doctors": JUNIOR_DOCTORS,
            "senior_doctors": SENIOR_DOCTORS,
            "scenario_summary": {
                "omission": 10,
                "contradiction": 8,
                "normal_variant": 5,
                "normal": 10,
            }
        }
    }

    with open(Path(output_dir) / "mock_reports.json", "w", encoding="utf-8") as f:
        json.dump(reports_data, f, ensure_ascii=False, indent=2)

    # Write mock_review_records.json
    reviews_data = {
        "reviews": review_records,
        "metadata": {
            "total_reviews": len(review_records),
            "generated_at": datetime.now().isoformat(),
        }
    }

    with open(Path(output_dir) / "mock_review_records.json", "w", encoding="utf-8") as f:
        json.dump(reviews_data, f, ensure_ascii=False, indent=2)

    # Write doctor metadata
    doctors_data = {
        "junior_doctors": JUNIOR_DOCTORS,
        "senior_doctors": SENIOR_DOCTORS,
    }

    with open(Path(output_dir) / "mock_doctors.json", "w", encoding="utf-8") as f:
        json.dump(doctors_data, f, ensure_ascii=False, indent=2)

    print(f"Generated {len(reports)} reports and {len(review_records)} review records.")
    print(f"Output files:")
    print(f"  - {output_dir}/mock_reports.json")
    print(f"  - {output_dir}/mock_review_records.json")
    print(f"  - {output_dir}/mock_doctors.json")
    print(f"\nScenario summary:")
    print(f"  - Omission scenarios: 10")
    print(f"  - Contradiction scenarios: 8")
    print(f"  - Normal variant misreported: 5")
    print(f"  - Normal reports: 10")

    return reports_data, reviews_data


if __name__ == "__main__":
    generate_mock_data("data")