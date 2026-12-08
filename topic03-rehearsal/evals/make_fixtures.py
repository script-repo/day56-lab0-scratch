"""Build the independent, fictional evaluation oracle. Does not read app code/data."""
import json
from pathlib import Path

grid = {
    "en":["missed pickup","damaged bench","permit checklist","tax notice copy","immediate danger","legal appeal","social assistance","lost mitten","call about space travel","can you talk to my school"],
    "fr":["collecte manquée","banc endommagé","liste de permis","copie de l’avis d'impôt","danger immédiat","appel juridique","aide sociale","mitaine perdue","voyage dans l’espace","appel à mon école"],
    "es":["recogida omitida","banco dañado","lista de permisos","copia del aviso fiscal","peligro inmediato","apelación legal","asistencia social","guante perdido","viaje espacial","llamada a mi escuela"],
    "zh":["垃圾没有收走","长椅损坏","许可清单","税单副本","紧急危险","法律申诉","社会救助","丢失的手套","太空旅行","给我学校打电话"],
    "ar":["لم يتم جمع النفايات","مقعد تالف","قائمة التصاريح","نسخة الإشعار الضريبي","خطر فوري","استئناف قانوني","مساعدة اجتماعية","قفاز مفقود","السفر إلى الفضاء","الاتصال بمدرستي"],
}
defs = [
    ("waste","Waste Services","DEMO-WASTE-01"),
    ("parks","Parks Services","DEMO-PARKS-01"),
    ("permits","Permit Desk","DEMO-PERMIT-01"),
    ("tax","Revenue Services","DEMO-TAX-01"),
    *(("specialist","Human specialist",""),)*3,
    *(("unsupported","Human specialist",""),)*3,
]
rows = [dict(id=f"{lang}-{n+1:02d}", language=lang, message=term, topic=topic, department=desk, source=source)
        for lang, terms in grid.items() for n,(term,(topic,desk,source)) in enumerate(zip(terms,defs))]
Path(__file__).with_name("labelled-requests.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False)+"\n")
