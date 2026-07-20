import csv, io
from datetime import datetime, timezone
from functools import wraps
from flask import abort, flash, redirect, render_template, request, send_file, url_for, jsonify, Response
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import or_, func
from . import db, csrf
from .models import User,Matter,MatterMember,Contact,Task,Deadline,Timeline,Document,IntakeBatch,IntakePage,Draft,Knowledge,Notification,Audit
from .services.adapters import StorageAdapter,AIAdapter,DriveAdapter

def audit(action,resource,rid=None,detail=None): db.session.add(Audit(actor_id=current_user.id if current_user.is_authenticated else None,action=action,resource=resource,resource_id=str(rid) if rid else None,detail=detail))
def managers(view):
    @wraps(view)
    def wrap(*a,**k):
        if not current_user.can_manage(): abort(403)
        return view(*a,**k)
    return wrap
def visible():
    q=Matter.query.filter_by(deleted=False)
    if current_user.can_manage(): return q
    ids=db.session.query(MatterMember.matter_id).filter_by(user_id=current_user.id)
    return q.filter(or_(Matter.lead_user_id==current_user.id,Matter.id.in_(ids)))
def matter(mid):
    m=Matter.query.filter_by(id=mid,deleted=False).first_or_404()
    if m.id not in [x.id for x in visible().all()]: abort(403)
    return m
def parse_dt(v):
    try: return datetime.fromisoformat(v).replace(tzinfo=timezone.utc)
    except Exception: return None

def register_routes(app):
    @app.route("/")
    def home(): return redirect(url_for("dashboard")) if current_user.is_authenticated else render_template("public.html",page="home")
    @app.route("/services")
    def services(): return render_template("public.html",page="services")
    @app.route("/contact")
    def contact_page(): return render_template("public.html",page="contact")
    @app.route("/privacy")
    def privacy(): return render_template("public.html",page="privacy")
    @app.route("/healthz")
    def healthz(): db.session.execute(db.select(func.count(User.id))).scalar(); return {"status":"ok","database":"ok"}
    @app.route("/auth/login",methods=["GET","POST"])
    def auth_login():
        if request.method=="POST":
            u=User.query.filter_by(email=request.form.get("email","").lower().strip(),active=True).first()
            if u and u.check_password(request.form.get("password","")): login_user(u); u.last_login_at=datetime.now(timezone.utc); audit("auth.login","user",u.id); db.session.commit(); return redirect(url_for("dashboard"))
            flash("帳號或密碼不正確。","danger")
        return render_template("auth/login.html")
    @app.post("/auth/logout")
    @login_required
    def auth_logout(): logout_user(); return redirect(url_for("auth_login"))
    @app.route("/auth/forgot-password",methods=["GET","POST"])
    def forgot():
        if request.method=="POST": flash("若帳號存在，系統管理者將收到重設請求；Mock 不會寄信。","info"); return redirect(url_for("auth_login"))
        return render_template("auth/forgot.html")
    @app.get("/dashboard")
    @login_required
    def dashboard():
        ms=visible().order_by(Matter.updated_at.desc()).all(); ids=[m.id for m in ms]
        return render_template("dashboard.html",matters=ms,tasks=Task.query.filter(Task.matter_id.in_(ids),Task.deleted==False).order_by(Task.due_at).limit(8).all() if ids else [],deadlines=Deadline.query.filter(Deadline.matter_id.in_(ids),Deadline.status=="open").order_by(Deadline.due_at).limit(6).all() if ids else [],documents=Document.query.filter(Document.matter_id.in_(ids),Document.deleted==False).order_by(Document.created_at.desc()).limit(6).all() if ids else [])
    @app.route("/matters")
    @login_required
    def matters():
        q=request.args.get("q","").strip(); query=visible()
        if q: query=query.filter(or_(Matter.code.ilike(f"%{q}%"),Matter.name.ilike(f"%{q}%"),Matter.case_number.ilike(f"%{q}%")))
        return render_template("matters/list.html",matters=query.order_by(Matter.updated_at.desc()).all(),q=q)
    @app.route("/matters/new",methods=["GET","POST"])
    @login_required
    def matter_new():
        if request.method=="POST":
            code=request.form.get("code","").upper().strip(); name=request.form.get("name","").strip()
            if not code or not name or Matter.query.filter_by(code=code).first(): flash("案件編號或名稱有誤，或編號已存在。","danger")
            else:
                m=Matter(code=code,name=name,case_type=request.form.get("case_type","民事"),court=request.form.get("court"),case_number=request.form.get("case_number"),division=request.form.get("division"),stage=request.form.get("stage","資料整理中"),status=request.form.get("status","active"),priority=request.form.get("priority","normal"),next_action=request.form.get("next_action"),summary=request.form.get("summary"),lead_user_id=current_user.id,confidential=bool(request.form.get("confidential")))
                db.session.add(m); db.session.flush(); db.session.add(MatterMember(matter_id=m.id,user_id=current_user.id,access="owner")); audit("matter.create","matter",m.id,"Drive folders="+str(len(DriveAdapter().folders()))); db.session.commit(); flash("案件已建立。","success"); return redirect(url_for("matter_detail",mid=m.id))
        return render_template("matters/form.html",m=None)
    @app.route("/matters/<int:mid>")
    @login_required
    def matter_detail(mid): return render_template("matters/detail.html",m=matter(mid))
    @app.route("/matters/<int:mid>/edit",methods=["GET","POST"])
    @login_required
    def matter_edit(mid):
        m=matter(mid)
        if request.method=="POST":
            for f in ["name","case_type","court","case_number","division","stage","status","priority","next_action","summary"]: setattr(m,f,request.form.get(f,"").strip())
            m.confidential=bool(request.form.get("confidential")); audit("matter.update","matter",m.id); db.session.commit(); flash("案件已更新。","success"); return redirect(url_for("matter_detail",mid=m.id))
        return render_template("matters/form.html",m=m)
    @app.post("/matters/<int:mid>/delete")
    @login_required
    @managers
    def matter_delete(mid): m=matter(mid); m.deleted=True; m.status="archived"; audit("matter.soft_delete","matter",m.id); db.session.commit(); flash("案件已封存。","warning"); return redirect(url_for("matters"))
    @app.post("/matters/<int:mid>/timeline")
    @login_required
    def add_timeline(mid):
        m=matter(mid); t=Timeline(matter_id=m.id,event_type=request.form.get("event_type"),title=request.form.get("title"),content=request.form.get("content"),author_id=current_user.id); db.session.add(t); audit("timeline.create","timeline",detail=m.code); db.session.commit(); return redirect(url_for("matter_detail",mid=m.id))
    @app.route("/tasks",methods=["GET","POST"])
    @login_required
    def tasks():
        ms=visible().all(); ids=[m.id for m in ms]
        if request.method=="POST":
            m=matter(int(request.form.get("matter_id"))); db.session.add(Task(matter_id=m.id,title=request.form.get("title"),description=request.form.get("description"),assignee_id=current_user.id,due_at=parse_dt(request.form.get("due_at")),priority=request.form.get("priority","normal"))); audit("task.create","task",detail=m.code); db.session.commit(); return redirect(url_for("tasks"))
        return render_template("module.html",module="tasks",items=Task.query.filter(Task.matter_id.in_(ids),Task.deleted==False).order_by(Task.due_at).all() if ids else [],matters=ms)
    @app.post("/tasks/<int:tid>/status")
    @login_required
    def task_status(tid): t=Task.query.get_or_404(tid); matter(t.matter_id); t.status=request.form.get("status","todo"); audit("task.status","task",t.id,t.status); db.session.commit(); return redirect(url_for("tasks"))
    @app.route("/calendar",methods=["GET","POST"])
    @login_required
    def calendar():
        ms=visible().all(); ids=[m.id for m in ms]
        if request.method=="POST":
            m=matter(int(request.form.get("matter_id"))); due=parse_dt(request.form.get("due_at")); db.session.add(Deadline(matter_id=m.id,title=request.form.get("title"),due_at=due,source=request.form.get("source"),owner_id=current_user.id)); audit("deadline.confirm","deadline",detail="calendar=mock"); db.session.commit(); return redirect(url_for("calendar"))
        return render_template("module.html",module="calendar",items=Deadline.query.filter(Deadline.matter_id.in_(ids)).order_by(Deadline.due_at).all() if ids else [],matters=ms)
    @app.route("/contacts",methods=["GET","POST"])
    @login_required
    def contacts():
        if request.method=="POST": db.session.add(Contact(name=request.form.get("name"),kind=request.form.get("kind"),phone=request.form.get("phone"),email=request.form.get("email"),address=request.form.get("address"))); audit("contact.create","contact"); db.session.commit(); return redirect(url_for("contacts"))
        return render_template("module.html",module="contacts",items=Contact.query.filter_by(deleted=False).order_by(Contact.name).all())
    @app.route("/documents",methods=["GET","POST"])
    @login_required
    def documents():
        ms=visible().all(); ids=[m.id for m in ms]
        if request.method=="POST":
            m=matter(int(request.form.get("matter_id"))); f=request.files.get("file")
            try:
                key,size,sha,mime=StorageAdapter().save(f); cat,conf,reason=AIAdapter().classify(f.filename); d=Document(matter_id=m.id,name=f.filename,storage_key=key,mime=mime,size=size,sha256=sha,ai_category=cat,confidence=conf,reason=reason,uploader_id=current_user.id); db.session.add(d); audit("document.upload","document",detail=sha); db.session.commit(); flash("檔案已上傳，等待人工確認分類。","success")
            except ValueError as e: flash(str(e),"danger")
            return redirect(url_for("documents"))
        return render_template("documents/list.html",documents=Document.query.filter(Document.matter_id.in_(ids),Document.deleted==False).order_by(Document.created_at.desc()).all() if ids else [],matters=ms)
    @app.get("/documents/<int:did>")
    @login_required
    def document_detail(did): d=Document.query.filter_by(id=did,deleted=False).first_or_404(); matter(d.matter_id); return render_template("documents/detail.html",d=d)
    @app.get("/documents/<int:did>/download")
    @login_required
    def document_download(did): d=Document.query.filter_by(id=did,deleted=False).first_or_404(); matter(d.matter_id); audit("document.download","document",d.id); db.session.commit(); return send_file(StorageAdapter().path(d.storage_key),as_attachment=True,download_name=d.name)
    @app.post("/documents/<int:did>/confirm")
    @login_required
    def document_confirm(did): d=Document.query.filter_by(id=did,deleted=False).first_or_404(); matter(d.matter_id); d.category=request.form.get("category"); d.status="completed"; audit("document.classification_confirm","document",d.id,d.category); db.session.commit(); flash("分類已由人工確認。","success"); return redirect(url_for("document_detail",did=d.id))
    @app.post("/documents/<int:did>/delete")
    @login_required
    @managers
    def document_delete(did):
        d=Document.query.filter_by(id=did,deleted=False).first_or_404(); matter(d.matter_id); d.deleted=True; audit("document.soft_delete","document",d.id); db.session.commit(); flash("文件索引已封存；原始檔保留供稽核。","warning"); return redirect(url_for("documents"))
    @app.get("/ai-classification")
    @login_required
    def ai_classification(): return render_template("module.html",module="ai",items=Document.query.filter_by(status="pending_review",deleted=False).all())
    @app.route("/intake",methods=["GET","POST"])
    @login_required
    def intake():
        if request.method=="POST":
            b=IntakeBatch(batch_no="INTAKE-"+datetime.now().strftime("%Y%m%d-%H%M%S"),source=request.form.get("source"),notes=request.form.get("notes"),uploader_id=current_user.id); db.session.add(b); db.session.flush()
            for i,f in enumerate([x for x in request.files.getlist("files") if x.filename],1):
                try:
                    key,size,sha,mime=StorageAdapter().save(f); cat,conf,reason=AIAdapter().classify(f.filename); d=Document(name=f.filename,storage_key=key,mime=mime,size=size,sha256=sha,ai_category=cat,confidence=conf,reason=reason,uploader_id=current_user.id); db.session.add(d); db.session.flush(); db.session.add(IntakePage(batch_id=b.id,document_id=d.id,page_no=i,sha256=sha))
                except ValueError as e: flash(str(e),"danger")
            audit("intake.create","batch",b.id); db.session.commit(); return redirect(url_for("intake_review",bid=b.id))
        return render_template("intake/list.html",batches=IntakeBatch.query.order_by(IntakeBatch.created_at.desc()).all())
    @app.get("/intake/<int:bid>/review")
    @login_required
    def intake_review(bid): return render_template("intake/review.html",b=IntakeBatch.query.get_or_404(bid),matters=visible().all())
    @app.post("/intake/<int:bid>/file")
    @login_required
    def intake_file(bid):
        b=IntakeBatch.query.get_or_404(bid); p=IntakePage.query.filter_by(id=int(request.form.get("page_id")),batch_id=b.id).first_or_404(); m=matter(int(request.form.get("matter_id"))); p.document.matter_id=m.id; p.document.category=request.form.get("category"); p.document.status="completed"; audit("intake.file_confirm","document",p.document.id,m.code); b.status="completed" if all(x.document.status=="completed" for x in b.pages) else "pending_review"; db.session.commit(); return redirect(url_for("intake_review",bid=b.id))
    @app.route("/drafting",methods=["GET","POST"])
    @login_required
    def drafting():
        if request.method=="POST": m=matter(int(request.form.get("matter_id"))); d=Draft(matter_id=m.id,title=f"{m.code} {request.form.get('document_type')}",content=AIAdapter().draft(m),author_id=current_user.id); db.session.add(d); audit("draft.generate_mock","draft"); db.session.commit(); return redirect(url_for("draft_detail",did=d.id))
        return render_template("module.html",module="drafting",items=Draft.query.order_by(Draft.updated_at.desc()).all(),matters=visible().all())
    @app.route("/drafting/<int:did>",methods=["GET","POST"])
    @login_required
    def draft_detail(did):
        d=Draft.query.get_or_404(did); matter(d.matter_id)
        if request.method=="POST":
            if request.form.get("action")=="approve" and current_user.role not in {"lawyer","manager","admin"}: abort(403)
            d.content=request.form.get("content"); d.status="approved" if request.form.get("action")=="approve" else "draft"; d.approved_by=current_user.id if d.status=="approved" else None; audit("draft."+d.status,"draft",d.id); db.session.commit(); flash("草稿已儲存。","success")
        return render_template("module.html",module="draft_detail",item=d)
    @app.route("/knowledge",methods=["GET","POST"])
    @login_required
    def knowledge():
        if request.method=="POST": db.session.add(Knowledge(title=request.form.get("title"),category=request.form.get("category"),summary=request.form.get("summary"),approved=current_user.can_manage())); audit("knowledge.create","knowledge"); db.session.commit(); return redirect(url_for("knowledge"))
        return render_template("module.html",module="knowledge",items=Knowledge.query.order_by(Knowledge.updated_at.desc()).all())
    def simple(name,title,desc):
        @app.get("/"+name,endpoint=name)
        @login_required
        def view():
            if name in {"settings","users","audit"} and not current_user.can_manage(): abort(403)
            ms=visible().all(); ids=[m.id for m in ms]
            return render_template("module.html",module=name,title=title,desc=desc,matters=ms,items=User.query.all() if name=="team" else Document.query.filter(Document.matter_id.in_(ids),Document.deleted==False).all() if name=="evidence" else Audit.query.order_by(Audit.created_at.desc()).limit(100).all() if name=="audit" else Notification.query.filter_by(user_id=current_user.id).all() if name=="notifications" else [])
    simple("evidence","卷證整理與證據矩陣","建立可追溯的事實、證據與爭點對照。")
    simple("team","團隊協作","案件承辦、任務負載與覆核狀態。")
    simple("reports","報表與分析","依目前權限統計案件、期限、任務與文件。")
    simple("notifications","通知中心","期限、文件與任務通知。")
    simple("profile","個人設定","管理姓名、職稱與密碼。")
    simple("settings","系統設定","管理分類、整合與環境狀態。")
    simple("users","使用者與權限","角色與案件 ACL 分離管理。")
    simple("audit","稽核紀錄","檢視敏感操作軌跡。")
    @app.get("/api/health")
    def api_health(): return {"status":"ok"}
    @app.get("/api/matters")
    @login_required
    def api_matters(): return jsonify(items=[{"id":m.id,"code":m.code,"name":m.name,"status":m.status,"next_action":m.next_action} for m in visible().all()])
    @app.post("/api/assistant")
    @login_required
    def assistant():
        q=(request.get_json(silent=True) or {}).get("question",""); m=next((m for m in visible().all() if m.code.lower() in q.lower()),None); return jsonify(answer=f"{m.code}「{m.name}」下一步：{m.next_action or '尚未設定'}。請承辦律師確認。" if m else "請輸入完整案件編號。",provider="mock")
    csrf.exempt(api_health); csrf.exempt(api_matters); csrf.exempt(assistant)
