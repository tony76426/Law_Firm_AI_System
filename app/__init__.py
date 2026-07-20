from pathlib import Path
from flask import Flask, jsonify, render_template, request, current_app
import click
from flask_login import LoginManager, current_user
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect
from flask_migrate import Migrate
from config import Config

db=SQLAlchemy(); login=LoginManager(); csrf=CSRFProtect(); migrate=Migrate()

def create_app(config=Config):
    app=Flask(__name__); app.config.from_object(config); Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True,exist_ok=True)
    db.init_app(app); login.init_app(app); csrf.init_app(app); migrate.init_app(app,db); login.login_view="auth_login"; login.login_message="請先登入。"
    from .models import User, Notification
    @login.user_loader
    def load(uid): return db.session.get(User,int(uid))
    from .routes import register_routes
    register_routes(app)
    @app.cli.command("create-admin")
    @click.option("--email",prompt=True)
    @click.option("--name",prompt=True)
    @click.option("--password",prompt=True,hide_input=True,confirmation_prompt=True)
    def create_admin(email,name,password):
        """Provision one production administrator without seed passwords."""
        user=User.query.filter_by(email=email.lower().strip()).first()
        if user: raise click.ClickException("此電子郵件已存在")
        if len(password)<12: raise click.ClickException("密碼至少 12 字元")
        user=User(email=email.lower().strip(),name=name.strip(),title="系統管理員",role="admin"); user.set_password(password); db.session.add(user); db.session.commit(); click.echo("管理員已建立")
    @app.template_filter("dt")
    def dt(v,fmt="%Y/%m/%d %H:%M"): return v.strftime(fmt) if v else "—"
    @app.context_processor
    def globals_():
        try: unread=Notification.query.filter_by(user_id=current_user.id,read=False).count() if current_user.is_authenticated else 0
        except Exception: unread=0
        return {"unread":unread}
    @app.errorhandler(403)
    def e403(e): return render_template("errors/error.html",code=403,title="您沒有存取權限",message="此功能需要額外角色或案件授權。"),403
    @app.errorhandler(404)
    def e404(e): return render_template("errors/error.html",code=404,title="找不到頁面",message="連結可能已更新或不存在。"),404
    @app.errorhandler(413)
    def e413(e): return render_template("errors/error.html",code=413,title="檔案超過上傳限制",message="請縮小檔案或調整 MAX_UPLOAD_MB。"),413
    @app.errorhandler(500)
    def e500(e): db.session.rollback(); return render_template("errors/error.html",code=500,title="系統暫時無法處理",message="重要動作不會顯示為假完成。"),500
    with app.app_context():
        if app.config.get("AUTO_INIT_DB"): db.create_all(); seed()
    return app

def seed():
    from datetime import datetime,timedelta,timezone
    from .models import User,Matter,Task,Deadline,Timeline,Contact,Knowledge,Notification,MatterMember
    if current_app.config.get("ENV_NAME")=="production" or User.query.first(): return
    a=User(email="admin@liran.law",name="陳律師",title="合夥律師",role="admin"); a.set_password("LiranDemo2026!")
    l=User(email="lawyer@liran.law",name="林律師",title="承辦律師",role="lawyer"); l.set_password("LiranDemo2026!")
    s=User(email="assistant@liran.law",name="王助理",title="法務助理",role="assistant"); s.set_password("LiranDemo2026!")
    db.session.add_all([a,l,s]); db.session.flush(); now=datetime.now(timezone.utc)
    matters=[Matter(code="KZY001",name="康振宇案件",court="臺北地方法院",case_number="115年度訴字第718號",division="群股",stage="訴訟準備",priority="high",next_action="完成言詞辯論狀與證據對照",summary="塗銷抵押權登記事件；卷證與索引分離管理。",lead_user_id=a.id),Matter(code="LIN023",name="林○○侵權案件",court="臺灣高等法院",case_number="115年度簡上字第199號",stage="資料整理中",next_action="整理二審攻防矩陣",summary="交通事故損害賠償二審。",lead_user_id=l.id),Matter(code="CHEN014",name="遺產分割案件",court="新北地方法院",case_number="115年度家繼訴字第40號",stage="待開庭",status="waiting_court",next_action="準備開庭資料包",lead_user_id=a.id)]
    db.session.add_all(matters); db.session.flush()
    db.session.add_all([MatterMember(matter_id=m.id,user_id=s.id) for m in matters]+[Task(matter_id=matters[0].id,title="核對抵押權設定資料",assignee_id=l.id,due_at=now+timedelta(days=2),priority="high",status="doing"),Task(matter_id=matters[1].id,title="整理交通事故卷證",assignee_id=s.id,due_at=now+timedelta(days=5)),Deadline(matter_id=matters[0].id,title="言詞辯論狀提出期限",due_at=now+timedelta(days=5),owner_id=a.id),Timeline(matter_id=matters[0].id,title="法院來文收件",content="命補正抵押權相關證據資料。",author_id=s.id),Contact(name="康振宇",phone="02-2270-1234",email="client@example.test",address="新北市土城區"),Knowledge(title="民事書狀證據引用規則",category="所內規範",summary="一主張一事實一證據，保存文件與頁碼來源。",approved=True),Notification(user_id=a.id,title="期限即將到期",message="KZY001 言詞辯論狀期限剩 5 日",link="/matters/1")])
    db.session.commit()
