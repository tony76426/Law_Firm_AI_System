from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash
from . import db

def now(): return datetime.now(timezone.utc)

class Stamp:
    created_at = db.Column(db.DateTime(timezone=True), default=now, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=now, onupdate=now, nullable=False)

class User(UserMixin, Stamp, db.Model):
    id=db.Column(db.Integer,primary_key=True); email=db.Column(db.String(255),unique=True,nullable=False,index=True)
    name=db.Column(db.String(80),nullable=False); title=db.Column(db.String(80),default="律師"); role=db.Column(db.String(30),default="lawyer",index=True)
    password_hash=db.Column(db.String(255),nullable=False); active=db.Column(db.Boolean,default=True); last_login_at=db.Column(db.DateTime(timezone=True))
    @property
    def is_active(self): return self.active
    def set_password(self,p): self.password_hash=generate_password_hash(p)
    def check_password(self,p): return check_password_hash(self.password_hash,p)
    def can_manage(self): return self.role in {"admin","manager"}

class Matter(Stamp, db.Model):
    id=db.Column(db.Integer,primary_key=True); code=db.Column(db.String(30),unique=True,nullable=False,index=True); name=db.Column(db.String(160),nullable=False,index=True)
    case_type=db.Column(db.String(40),default="民事"); court=db.Column(db.String(120)); case_number=db.Column(db.String(100)); division=db.Column(db.String(30))
    stage=db.Column(db.String(50),default="資料整理中"); status=db.Column(db.String(30),default="active",index=True); priority=db.Column(db.String(20),default="normal")
    next_action=db.Column(db.String(255)); summary=db.Column(db.Text); lead_user_id=db.Column(db.Integer,db.ForeignKey("user.id"),nullable=False); confidential=db.Column(db.Boolean,default=False); deleted=db.Column(db.Boolean,default=False)
    lead_user=db.relationship("User")

class MatterMember(Stamp, db.Model):
    id=db.Column(db.Integer,primary_key=True); matter_id=db.Column(db.Integer,db.ForeignKey("matter.id"),index=True); user_id=db.Column(db.Integer,db.ForeignKey("user.id"),index=True); access=db.Column(db.String(30),default="editor")

class Contact(Stamp, db.Model):
    id=db.Column(db.Integer,primary_key=True); name=db.Column(db.String(100),nullable=False,index=True); kind=db.Column(db.String(30),default="自然人"); phone=db.Column(db.String(40)); email=db.Column(db.String(255)); address=db.Column(db.String(255)); deleted=db.Column(db.Boolean,default=False)

class Task(Stamp, db.Model):
    id=db.Column(db.Integer,primary_key=True); matter_id=db.Column(db.Integer,db.ForeignKey("matter.id"),index=True); title=db.Column(db.String(180),nullable=False); description=db.Column(db.Text); assignee_id=db.Column(db.Integer,db.ForeignKey("user.id")); due_at=db.Column(db.DateTime(timezone=True)); priority=db.Column(db.String(20),default="normal"); status=db.Column(db.String(30),default="todo",index=True); deleted=db.Column(db.Boolean,default=False)
    matter=db.relationship("Matter",backref="tasks"); assignee=db.relationship("User")

class Deadline(Stamp, db.Model):
    id=db.Column(db.Integer,primary_key=True); matter_id=db.Column(db.Integer,db.ForeignKey("matter.id"),index=True); title=db.Column(db.String(180),nullable=False); due_at=db.Column(db.DateTime(timezone=True),nullable=False,index=True); source=db.Column(db.String(30),default="法院指定"); owner_id=db.Column(db.Integer,db.ForeignKey("user.id")); status=db.Column(db.String(30),default="open")
    matter=db.relationship("Matter",backref="deadlines"); owner=db.relationship("User")

class Timeline(Stamp, db.Model):
    id=db.Column(db.Integer,primary_key=True); matter_id=db.Column(db.Integer,db.ForeignKey("matter.id"),index=True); event_type=db.Column(db.String(30),default="內部備註"); title=db.Column(db.String(180),nullable=False); content=db.Column(db.Text); author_id=db.Column(db.Integer,db.ForeignKey("user.id"))
    matter=db.relationship("Matter",backref="timeline"); author=db.relationship("User")

class Document(Stamp, db.Model):
    id=db.Column(db.Integer,primary_key=True); matter_id=db.Column(db.Integer,db.ForeignKey("matter.id"),index=True); name=db.Column(db.String(255),nullable=False,index=True); storage_key=db.Column(db.String(255),unique=True,nullable=False); mime=db.Column(db.String(120)); size=db.Column(db.Integer,default=0); sha256=db.Column(db.String(64),index=True); category=db.Column(db.String(80),default="待分類"); ai_category=db.Column(db.String(80)); confidence=db.Column(db.Float); reason=db.Column(db.String(255)); status=db.Column(db.String(30),default="pending_review"); uploader_id=db.Column(db.Integer,db.ForeignKey("user.id")); deleted=db.Column(db.Boolean,default=False)
    matter=db.relationship("Matter",backref="documents"); uploader=db.relationship("User")

class IntakeBatch(Stamp, db.Model):
    id=db.Column(db.Integer,primary_key=True); batch_no=db.Column(db.String(40),unique=True,index=True); source=db.Column(db.String(50),default="紙本掃描"); notes=db.Column(db.Text); status=db.Column(db.String(30),default="pending_review"); uploader_id=db.Column(db.Integer,db.ForeignKey("user.id")); uploader=db.relationship("User")

class IntakePage(Stamp, db.Model):
    id=db.Column(db.Integer,primary_key=True); batch_id=db.Column(db.Integer,db.ForeignKey("intake_batch.id"),index=True); document_id=db.Column(db.Integer,db.ForeignKey("document.id")); page_no=db.Column(db.Integer); sha256=db.Column(db.String(64)); batch=db.relationship("IntakeBatch",backref="pages"); document=db.relationship("Document")

class Draft(Stamp, db.Model):
    id=db.Column(db.Integer,primary_key=True); matter_id=db.Column(db.Integer,db.ForeignKey("matter.id")); title=db.Column(db.String(180)); content=db.Column(db.Text); status=db.Column(db.String(30),default="draft"); author_id=db.Column(db.Integer,db.ForeignKey("user.id")); approved_by=db.Column(db.Integer,db.ForeignKey("user.id")); matter=db.relationship("Matter")

class Knowledge(Stamp, db.Model):
    id=db.Column(db.Integer,primary_key=True); title=db.Column(db.String(180),nullable=False); category=db.Column(db.String(60),default="研究筆記"); summary=db.Column(db.Text); approved=db.Column(db.Boolean,default=False)

class Notification(Stamp, db.Model):
    id=db.Column(db.Integer,primary_key=True); user_id=db.Column(db.Integer,db.ForeignKey("user.id"),index=True); title=db.Column(db.String(180)); message=db.Column(db.String(255)); link=db.Column(db.String(255)); read=db.Column(db.Boolean,default=False)

class Audit(db.Model):
    id=db.Column(db.Integer,primary_key=True); actor_id=db.Column(db.Integer,db.ForeignKey("user.id")); action=db.Column(db.String(100),index=True); resource=db.Column(db.String(80)); resource_id=db.Column(db.String(80)); detail=db.Column(db.Text); created_at=db.Column(db.DateTime(timezone=True),default=now,index=True)
