from src.models.user import db
from datetime import datetime
import json

class TherapeuticTechnique(db.Model):
    """Modèle pour les techniques thérapeutiques"""
    __tablename__ = 'therapeutic_techniques'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    category = db.Column(db.String(100), nullable=False)  # 'TCCCE', 'ACT', 'Schemas', etc.
    subcategory = db.Column(db.String(100))  # 'cognitive', 'behavioral', 'emotional'
    description = db.Column(db.Text)
    objectives = db.Column(db.Text)  # JSON array des objectifs
    indications = db.Column(db.Text)  # JSON array des indications
    contraindications = db.Column(db.Text)  # JSON array des contre-indications
    step_by_step = db.Column(db.Text)  # JSON array des étapes
    materials_needed = db.Column(db.Text)  # JSON array du matériel nécessaire
    duration_minutes = db.Column(db.Integer)
    difficulty_level = db.Column(db.String(50))  # 'beginner', 'intermediate', 'advanced'
    examples = db.Column(db.Text)  # JSON array d'exemples
    tips = db.Column(db.Text)  # JSON array de conseils
    references = db.Column(db.Text)  # JSON array de références
    is_active = db.Column(db.Boolean, default=True)
    usage_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __init__(self, name, category, description=None, subcategory=None, 
                 objectives=None, indications=None, contraindications=None,
                 step_by_step=None, materials_needed=None, duration_minutes=None,
                 difficulty_level='beginner', examples=None, tips=None, references=None):
        self.name = name
        self.category = category
        self.subcategory = subcategory
        self.description = description
        self.duration_minutes = duration_minutes
        self.difficulty_level = difficulty_level
        self.objectives = json.dumps(objectives) if objectives else None
        self.indications = json.dumps(indications) if indications else None
        self.contraindications = json.dumps(contraindications) if contraindications else None
        self.step_by_step = json.dumps(step_by_step) if step_by_step else None
        self.materials_needed = json.dumps(materials_needed) if materials_needed else None
        self.examples = json.dumps(examples) if examples else None
        self.tips = json.dumps(tips) if tips else None
        self.references = json.dumps(references) if references else None
    
    def get_objectives(self):
        return json.loads(self.objectives) if self.objectives else []
    
    def get_indications(self):
        return json.loads(self.indications) if self.indications else []
    
    def get_contraindications(self):
        return json.loads(self.contraindications) if self.contraindications else []
    
    def get_step_by_step(self):
        return json.loads(self.step_by_step) if self.step_by_step else []
    
    def get_materials_needed(self):
        return json.loads(self.materials_needed) if self.materials_needed else []
    
    def get_examples(self):
        return json.loads(self.examples) if self.examples else []
    
    def get_tips(self):
        return json.loads(self.tips) if self.tips else []
    
    def get_references(self):
        return json.loads(self.references) if self.references else []
    
    def increment_usage(self):
        """Incrémente le compteur d'utilisation"""
        self.usage_count += 1
        self.updated_at = datetime.utcnow()
    
    def to_dict(self):
        """Convertit l'objet en dictionnaire pour l'API"""
        return {
            'id': self.id,
            'name': self.name,
            'category': self.category,
            'subcategory': self.subcategory,
            'description': self.description,
            'objectives': self.get_objectives(),
            'indications': self.get_indications(),
            'contraindications': self.get_contraindications(),
            'step_by_step': self.get_step_by_step(),
            'materials_needed': self.get_materials_needed(),
            'duration_minutes': self.duration_minutes,
            'difficulty_level': self.difficulty_level,
            'examples': self.get_examples(),
            'tips': self.get_tips(),
            'references': self.get_references(),
            'is_active': self.is_active,
            'usage_count': self.usage_count,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

class AssessmentTool(db.Model):
    """Modèle pour les outils d'évaluation"""
    __tablename__ = 'assessment_tools'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    acronym = db.Column(db.String(20))  # Ex: 'BDI-II', 'GAD-7'
    category = db.Column(db.String(100), nullable=False)  # 'depression', 'anxiety', 'personality', etc.
    target_population = db.Column(db.String(255))  # 'adultes', 'adolescents', 'enfants'
    description = db.Column(db.Text)
    purpose = db.Column(db.Text)  # Objectif de l'évaluation
    administration_time = db.Column(db.Integer)  # Temps en minutes
    scoring_method = db.Column(db.Text)  # Méthode de cotation
    interpretation_guide = db.Column(db.Text)  # Guide d'interprétation
    questions = db.Column(db.Text)  # JSON array des questions
    scoring_rules = db.Column(db.Text)  # JSON object des règles de cotation
    norms = db.Column(db.Text)  # JSON object des normes
    validity_reliability = db.Column(db.Text)  # Informations sur validité/fidélité
    references = db.Column(db.Text)  # JSON array de références
    is_active = db.Column(db.Boolean, default=True)
    usage_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __init__(self, name, category, acronym=None, target_population=None,
                 description=None, purpose=None, administration_time=None,
                 scoring_method=None, interpretation_guide=None, questions=None,
                 scoring_rules=None, norms=None, validity_reliability=None, references=None):
        self.name = name
        self.acronym = acronym
        self.category = category
        self.target_population = target_population
        self.description = description
        self.purpose = purpose
        self.administration_time = administration_time
        self.scoring_method = scoring_method
        self.interpretation_guide = interpretation_guide
        self.validity_reliability = validity_reliability
        self.questions = json.dumps(questions) if questions else None
        self.scoring_rules = json.dumps(scoring_rules) if scoring_rules else None
        self.norms = json.dumps(norms) if norms else None
        self.references = json.dumps(references) if references else None
    
    def get_questions(self):
        return json.loads(self.questions) if self.questions else []
    
    def get_scoring_rules(self):
        return json.loads(self.scoring_rules) if self.scoring_rules else {}
    
    def get_norms(self):
        return json.loads(self.norms) if self.norms else {}
    
    def get_references(self):
        return json.loads(self.references) if self.references else []
    
    def increment_usage(self):
        """Incrémente le compteur d'utilisation"""
        self.usage_count += 1
        self.updated_at = datetime.utcnow()
    
    def to_dict(self):
        """Convertit l'objet en dictionnaire pour l'API"""
        return {
            'id': self.id,
            'name': self.name,
            'acronym': self.acronym,
            'category': self.category,
            'target_population': self.target_population,
            'description': self.description,
            'purpose': self.purpose,
            'administration_time': self.administration_time,
            'scoring_method': self.scoring_method,
            'interpretation_guide': self.interpretation_guide,
            'questions': self.get_questions(),
            'scoring_rules': self.get_scoring_rules(),
            'norms': self.get_norms(),
            'validity_reliability': self.validity_reliability,
            'references': self.get_references(),
            'is_active': self.is_active,
            'usage_count': self.usage_count,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

class AssessmentSession(db.Model):
    """Modèle pour les sessions d'évaluation"""
    __tablename__ = 'assessment_sessions'
    
    id = db.Column(db.Integer, primary_key=True)
    assessment_tool_id = db.Column(db.Integer, db.ForeignKey('assessment_tools.id'), nullable=False)
    patient_id = db.Column(db.String(50))  # Identifiant anonymisé
    session_date = db.Column(db.Date)
    responses = db.Column(db.Text)  # JSON object des réponses
    raw_score = db.Column(db.Float)
    scaled_score = db.Column(db.Float)
    percentile = db.Column(db.Float)
    interpretation = db.Column(db.Text)
    notes = db.Column(db.Text)
    status = db.Column(db.String(50), default='completed')  # 'in_progress', 'completed', 'cancelled'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relations
    assessment_tool = db.relationship('AssessmentTool', backref='sessions')
    
    def __init__(self, assessment_tool_id, patient_id=None, session_date=None,
                 responses=None, raw_score=None, scaled_score=None, 
                 percentile=None, interpretation=None, notes=None):
        self.assessment_tool_id = assessment_tool_id
        self.patient_id = patient_id
        self.session_date = session_date
        self.raw_score = raw_score
        self.scaled_score = scaled_score
        self.percentile = percentile
        self.interpretation = interpretation
        self.notes = notes
        self.responses = json.dumps(responses) if responses else None
    
    def get_responses(self):
        return json.loads(self.responses) if self.responses else {}
    
    def set_responses(self, responses_dict):
        self.responses = json.dumps(responses_dict)
        self.updated_at = datetime.utcnow()
    
    def to_dict(self):
        """Convertit l'objet en dictionnaire pour l'API"""
        return {
            'id': self.id,
            'assessment_tool_id': self.assessment_tool_id,
            'patient_id': self.patient_id,
            'session_date': self.session_date.isoformat() if self.session_date else None,
            'responses': self.get_responses(),
            'raw_score': self.raw_score,
            'scaled_score': self.scaled_score,
            'percentile': self.percentile,
            'interpretation': self.interpretation,
            'notes': self.notes,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'assessment_tool': self.assessment_tool.to_dict() if self.assessment_tool else None
        }

class ClinicalGuide(db.Model):
    """Modèle pour les guides cliniques"""
    __tablename__ = 'clinical_guides'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    category = db.Column(db.String(100), nullable=False)  # 'diagnostic', 'intervention', 'evaluation'
    target_condition = db.Column(db.String(255))  # Trouble ciblé
    content = db.Column(db.Text, nullable=False)  # Contenu du guide en Markdown
    summary = db.Column(db.Text)  # Résumé court
    keywords = db.Column(db.Text)  # JSON array de mots-clés
    difficulty_level = db.Column(db.String(50), default='intermediate')
    estimated_reading_time = db.Column(db.Integer)  # Temps de lecture en minutes
    references = db.Column(db.Text)  # JSON array de références
    is_active = db.Column(db.Boolean, default=True)
    view_count = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __init__(self, title, category, content, target_condition=None,
                 summary=None, keywords=None, difficulty_level='intermediate',
                 estimated_reading_time=None, references=None):
        self.title = title
        self.category = category
        self.content = content
        self.target_condition = target_condition
        self.summary = summary
        self.difficulty_level = difficulty_level
        self.estimated_reading_time = estimated_reading_time
        self.keywords = json.dumps(keywords) if keywords else None
        self.references = json.dumps(references) if references else None
    
    def get_keywords(self):
        return json.loads(self.keywords) if self.keywords else []
    
    def get_references(self):
        return json.loads(self.references) if self.references else []
    
    def increment_view(self):
        """Incrémente le compteur de vues"""
        self.view_count += 1
        self.updated_at = datetime.utcnow()
    
    def to_dict(self):
        """Convertit l'objet en dictionnaire pour l'API"""
        return {
            'id': self.id,
            'title': self.title,
            'category': self.category,
            'target_condition': self.target_condition,
            'content': self.content,
            'summary': self.summary,
            'keywords': self.get_keywords(),
            'difficulty_level': self.difficulty_level,
            'estimated_reading_time': self.estimated_reading_time,
            'references': self.get_references(),
            'is_active': self.is_active,
            'view_count': self.view_count,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

class PersonalityProfile(db.Model):
    """Modèle pour les profils de personnalité"""
    __tablename__ = 'personality_profiles'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.String(50), nullable=False)  # Identifiant anonymisé
    profile_date = db.Column(db.Date)
    big_five_scores = db.Column(db.Text)  # JSON object des scores Big Five
    schema_scores = db.Column(db.Text)  # JSON object des scores de schémas
    attachment_style = db.Column(db.String(100))
    defense_mechanisms = db.Column(db.Text)  # JSON array des mécanismes de défense
    strengths = db.Column(db.Text)  # JSON array des forces
    vulnerabilities = db.Column(db.Text)  # JSON array des vulnérabilités
    therapeutic_recommendations = db.Column(db.Text)  # JSON array de recommandations
    confidence_level = db.Column(db.String(50), default='medium')
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __init__(self, patient_id, profile_date=None, big_five_scores=None,
                 schema_scores=None, attachment_style=None, defense_mechanisms=None,
                 strengths=None, vulnerabilities=None, therapeutic_recommendations=None,
                 confidence_level='medium', notes=None):
        self.patient_id = patient_id
        self.profile_date = profile_date
        self.attachment_style = attachment_style
        self.confidence_level = confidence_level
        self.notes = notes
        self.big_five_scores = json.dumps(big_five_scores) if big_five_scores else None
        self.schema_scores = json.dumps(schema_scores) if schema_scores else None
        self.defense_mechanisms = json.dumps(defense_mechanisms) if defense_mechanisms else None
        self.strengths = json.dumps(strengths) if strengths else None
        self.vulnerabilities = json.dumps(vulnerabilities) if vulnerabilities else None
        self.therapeutic_recommendations = json.dumps(therapeutic_recommendations) if therapeutic_recommendations else None
    
    def get_big_five_scores(self):
        return json.loads(self.big_five_scores) if self.big_five_scores else {}
    
    def get_schema_scores(self):
        return json.loads(self.schema_scores) if self.schema_scores else {}
    
    def get_defense_mechanisms(self):
        return json.loads(self.defense_mechanisms) if self.defense_mechanisms else []
    
    def get_strengths(self):
        return json.loads(self.strengths) if self.strengths else []
    
    def get_vulnerabilities(self):
        return json.loads(self.vulnerabilities) if self.vulnerabilities else []
    
    def get_therapeutic_recommendations(self):
        return json.loads(self.therapeutic_recommendations) if self.therapeutic_recommendations else []
    
    def to_dict(self):
        """Convertit l'objet en dictionnaire pour l'API"""
        return {
            'id': self.id,
            'patient_id': self.patient_id,
            'profile_date': self.profile_date.isoformat() if self.profile_date else None,
            'big_five_scores': self.get_big_five_scores(),
            'schema_scores': self.get_schema_scores(),
            'attachment_style': self.attachment_style,
            'defense_mechanisms': self.get_defense_mechanisms(),
            'strengths': self.get_strengths(),
            'vulnerabilities': self.get_vulnerabilities(),
            'therapeutic_recommendations': self.get_therapeutic_recommendations(),
            'confidence_level': self.confidence_level,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

