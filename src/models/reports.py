from src.models.user import db
from datetime import datetime
import json

class ReportTemplate(db.Model):
    """Modèle pour les templates de rapports"""
    __tablename__ = 'report_templates'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    type = db.Column(db.String(100), nullable=False)  # 'compte_rendu', 'note_seance', 'plan_prise_charge', etc.
    description = db.Column(db.Text)
    template_content = db.Column(db.Text, nullable=False)  # JSON structure
    is_active = db.Column(db.Boolean, default=True)
    is_default = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __init__(self, name, type, template_content, description=None):
        self.name = name
        self.type = type
        self.description = description
        self.template_content = json.dumps(template_content) if isinstance(template_content, dict) else template_content
    
    def get_template_content(self):
        """Retourne le contenu du template sous forme de dictionnaire"""
        if self.template_content:
            return json.loads(self.template_content)
        return {}
    
    def set_template_content(self, content_dict):
        """Définit le contenu du template à partir d'un dictionnaire"""
        self.template_content = json.dumps(content_dict)
        self.updated_at = datetime.utcnow()
    
    def to_dict(self):
        """Convertit l'objet en dictionnaire pour l'API"""
        return {
            'id': self.id,
            'name': self.name,
            'type': self.type,
            'description': self.description,
            'template_content': self.get_template_content(),
            'is_active': self.is_active,
            'is_default': self.is_default,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

class ClinicalReport(db.Model):
    """Modèle pour les rapports cliniques"""
    __tablename__ = 'clinical_reports'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    type = db.Column(db.String(100), nullable=False)
    template_id = db.Column(db.Integer, db.ForeignKey('report_templates.id'))
    content = db.Column(db.Text)  # JSON structure avec le contenu
    patient_id = db.Column(db.String(50))  # Identifiant anonymisé du patient
    session_date = db.Column(db.Date)
    status = db.Column(db.String(50), default='draft')  # 'draft', 'completed', 'archived'
    tags = db.Column(db.Text)  # JSON array des tags
    notes = db.Column(db.Text)  # Notes privées du thérapeute
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relations
    template = db.relationship('ReportTemplate', backref='reports')
    
    def __init__(self, title, type, content=None, patient_id=None, session_date=None, template_id=None):
        self.title = title
        self.type = type
        self.patient_id = patient_id
        self.session_date = session_date
        self.template_id = template_id
        self.content = json.dumps(content) if content else None
    
    def get_content(self):
        """Retourne le contenu sous forme de dictionnaire"""
        if self.content:
            return json.loads(self.content)
        return {}
    
    def set_content(self, content_dict):
        """Définit le contenu à partir d'un dictionnaire"""
        self.content = json.dumps(content_dict)
        self.updated_at = datetime.utcnow()
    
    def get_tags(self):
        """Retourne les tags sous forme de liste"""
        if self.tags:
            return json.loads(self.tags)
        return []
    
    def set_tags(self, tags_list):
        """Définit les tags à partir d'une liste"""
        self.tags = json.dumps(tags_list)
    
    def to_dict(self):
        """Convertit l'objet en dictionnaire pour l'API"""
        return {
            'id': self.id,
            'title': self.title,
            'type': self.type,
            'template_id': self.template_id,
            'content': self.get_content(),
            'patient_id': self.patient_id,
            'session_date': self.session_date.isoformat() if self.session_date else None,
            'status': self.status,
            'tags': self.get_tags(),
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'template': self.template.to_dict() if self.template else None
        }

class WritingSuggestion(db.Model):
    """Modèle pour les suggestions d'écriture"""
    __tablename__ = 'writing_suggestions'
    
    id = db.Column(db.Integer, primary_key=True)
    context = db.Column(db.String(100), nullable=False)  # 'symptomes', 'diagnostic', 'intervention', etc.
    trigger_keywords = db.Column(db.Text)  # JSON array des mots-clés déclencheurs
    suggestion_text = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(100))  # 'TCCCE', 'ACT', 'Schemas', etc.
    priority = db.Column(db.Integer, default=1)  # 1-5, 5 étant le plus prioritaire
    is_active = db.Column(db.Boolean, default=True)
    usage_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __init__(self, context, suggestion_text, trigger_keywords=None, category=None, priority=1):
        self.context = context
        self.suggestion_text = suggestion_text
        self.category = category
        self.priority = priority
        self.trigger_keywords = json.dumps(trigger_keywords) if trigger_keywords else None
    
    def get_trigger_keywords(self):
        """Retourne les mots-clés déclencheurs sous forme de liste"""
        if self.trigger_keywords:
            return json.loads(self.trigger_keywords)
        return []
    
    def set_trigger_keywords(self, keywords_list):
        """Définit les mots-clés déclencheurs à partir d'une liste"""
        self.trigger_keywords = json.dumps(keywords_list)
    
    def increment_usage(self):
        """Incrémente le compteur d'utilisation"""
        self.usage_count += 1
    
    def to_dict(self):
        """Convertit l'objet en dictionnaire pour l'API"""
        return {
            'id': self.id,
            'context': self.context,
            'trigger_keywords': self.get_trigger_keywords(),
            'suggestion_text': self.suggestion_text,
            'category': self.category,
            'priority': self.priority,
            'is_active': self.is_active,
            'usage_count': self.usage_count,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class DeontologyCheck(db.Model):
    """Modèle pour les vérifications déontologiques"""
    __tablename__ = 'deontology_checks'
    
    id = db.Column(db.Integer, primary_key=True)
    rule_name = db.Column(db.String(255), nullable=False)
    rule_description = db.Column(db.Text)
    check_pattern = db.Column(db.Text)  # Pattern regex ou mots-clés à vérifier
    severity = db.Column(db.String(50), default='warning')  # 'info', 'warning', 'error'
    suggestion = db.Column(db.Text)  # Suggestion pour corriger
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __init__(self, rule_name, check_pattern, rule_description=None, severity='warning', suggestion=None):
        self.rule_name = rule_name
        self.rule_description = rule_description
        self.check_pattern = check_pattern
        self.severity = severity
        self.suggestion = suggestion
    
    def to_dict(self):
        """Convertit l'objet en dictionnaire pour l'API"""
        return {
            'id': self.id,
            'rule_name': self.rule_name,
            'rule_description': self.rule_description,
            'check_pattern': self.check_pattern,
            'severity': self.severity,
            'suggestion': self.suggestion,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class ReportVersion(db.Model):
    """Modèle pour le versioning des rapports"""
    __tablename__ = 'report_versions'
    
    id = db.Column(db.Integer, primary_key=True)
    report_id = db.Column(db.Integer, db.ForeignKey('clinical_reports.id'), nullable=False)
    version_number = db.Column(db.Integer, nullable=False)
    content_snapshot = db.Column(db.Text)  # Snapshot du contenu à cette version
    change_summary = db.Column(db.Text)  # Résumé des changements
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relations
    report = db.relationship('ClinicalReport', backref='versions')
    
    def __init__(self, report_id, version_number, content_snapshot, change_summary=None):
        self.report_id = report_id
        self.version_number = version_number
        self.content_snapshot = content_snapshot
        self.change_summary = change_summary
    
    def get_content_snapshot(self):
        """Retourne le snapshot du contenu sous forme de dictionnaire"""
        if self.content_snapshot:
            return json.loads(self.content_snapshot)
        return {}
    
    def to_dict(self):
        """Convertit l'objet en dictionnaire pour l'API"""
        return {
            'id': self.id,
            'report_id': self.report_id,
            'version_number': self.version_number,
            'content_snapshot': self.get_content_snapshot(),
            'change_summary': self.change_summary,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

