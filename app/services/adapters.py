import hashlib, uuid
from pathlib import Path
from flask import current_app
from werkzeug.utils import secure_filename

ALLOWED={"pdf","doc","docx","png","jpg","jpeg","tif","tiff","txt"}
class StorageAdapter:
    def save(self,f):
        name=secure_filename(f.filename or ""); ext=name.rsplit(".",1)[-1].lower() if "." in name else ""
        if ext not in ALLOWED: raise ValueError("不支援此檔案格式")
        data=f.read()
        if not data: raise ValueError("不能上傳空白檔案")
        key=f"{uuid.uuid4().hex}.{ext}"; path=Path(current_app.config["UPLOAD_FOLDER"]); path.mkdir(parents=True,exist_ok=True); (path/key).write_bytes(data)
        return key,len(data),hashlib.sha256(data).hexdigest(),f.mimetype or "application/octet-stream"
    def path(self,key):
        root=Path(current_app.config["UPLOAD_FOLDER"]).resolve(); target=(root/key).resolve()
        if target.parent != root: raise ValueError("不安全的檔案路徑")
        return target

class AIAdapter:
    provider="mock"
    def classify(self,name):
        rules=[(("法院","判決","裁定","通知"),"法院文件",.94),(("證據","照片","附件"),"卷證與證據",.89),(("書狀","答辯","起訴"),"書狀與草稿",.93),(("筆錄","錄音"),"筆錄與錄音",.91),(("委任","當事人"),"當事人資料",.90)]
        for words,cat,conf in rules:
            if any(w in name for w in words): return cat,conf,"檔名命中分類規則，仍須人工確認"
        return "其他",.62,"未命中明確規則，需人工確認"
    def draft(self,m): return f"【AI 草稿，未經律師核准】\n\n{m.code} {m.name}\n\n壹、案件摘要\n{m.summary or '待承辦律師補充來源。'}\n\n貳、事實與理由\n一、請依一主張一事實一證據逐項補充。\n二、無來源內容不得作為正式主張。"

class DriveAdapter:
    mode="mock"
    def folders(self): return ["00_Inbox_待分類","01_當事人資料","02_法院文件","03_卷證與證據","04_筆錄與錄音","05_書狀與草稿","06_往來與收發文","07_研究與法條","99_其他"]

class IntegrationAdapters:
    email="mock"; calendar="mock"; line="mock"
