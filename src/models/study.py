from src.models.user import db
from datetime import datetime, date
import json

class DailyStudyPage(db.Model):
    """Modèle pour les pages d'étude quotidiennes"""
    __tablename__ = 'daily_study_pages'
    
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False, unique=True)
    title = db.Column(db.String(255), nullable=False)
    content = db.Column(db.Text)  # JSON string avec le contenu structuré
    is_generated = db.Column(db.Boolean, default=False)
    is_completed = db.Column(db.Boolean, default=False)
    completion_time = db.Column(db.DateTime)
    user_notes = db.Column(db.Text)
    difficulty_rating = db.Column(db.Integer)  # 1-5
    usefulness_rating = db.Column(db.Integer)  # 1-5
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __init__(self, date, title, content=None):
        self.date = date
        self.title = title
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
    
    def mark_completed(self, user_notes=None, difficulty_rating=None, usefulness_rating=None):
        """Marque la page comme terminée avec feedback"""
        self.is_completed = True
        self.completion_time = datetime.utcnow()
        if user_notes:
            self.user_notes = user_notes
        if difficulty_rating:
            self.difficulty_rating = difficulty_rating
        if usefulness_rating:
            self.usefulness_rating = usefulness_rating
    
    def to_dict(self):
        """Convertit l'objet en dictionnaire pour l'API"""
        return {
            'id': self.id,
            'date': self.date.isoformat() if self.date else None,
            'title': self.title,
            'content': self.get_content(),
            'is_generated': self.is_generated,
            'is_completed': self.is_completed,
            'completion_time': self.completion_time.isoformat() if self.completion_time else None,
            'user_notes': self.user_notes,
            'difficulty_rating': self.difficulty_rating,
            'usefulness_rating': self.usefulness_rating,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

class StudyPreferences(db.Model):
    """Modèle pour les préférences d'étude de l'utilisateur"""
    __tablename__ = 'study_preferences'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, default=1)  # Pour l'instant un seul utilisateur
    preferred_topics = db.Column(db.Text)  # JSON array des sujets préférés
    difficulty_level = db.Column(db.String(20), default='intermediate')  # beginner, intermediate, advanced
    study_duration = db.Column(db.Integer, default=30)  # minutes
    preferred_time = db.Column(db.Time)  # heure préférée pour l'étude
    include_cases = db.Column(db.Boolean, default=True)
    include_techniques = db.Column(db.Boolean, default=True)
    include_theory = db.Column(db.Boolean, default=True)
    include_assessments = db.Column(db.Boolean, default=True)
    focus_areas = db.Column(db.Text)  # JSON array des domaines à approfondir
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __init__(self, user_id=1, **kwargs):
        self.user_id = user_id
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
    
    def get_preferred_topics(self):
        """Retourne les sujets préférés sous forme de liste"""
        if self.preferred_topics:
            return json.loads(self.preferred_topics)
        return []
    
    def set_preferred_topics(self, topics_list):
        """Définit les sujets préférés à partir d'une liste"""
        self.preferred_topics = json.dumps(topics_list)
    
    def get_focus_areas(self):
        """Retourne les domaines de focus sous forme de liste"""
        if self.focus_areas:
            return json.loads(self.focus_areas)
        return []
    
    def set_focus_areas(self, areas_list):
        """Définit les domaines de focus à partir d'une liste"""
        self.focus_areas = json.dumps(areas_list)
    
    def to_dict(self):
        """Convertit l'objet en dictionnaire pour l'API"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'preferred_topics': self.get_preferred_topics(),
            'difficulty_level': self.difficulty_level,
            'study_duration': self.study_duration,
            'preferred_time': self.preferred_time.isoformat() if self.preferred_time else None,
            'include_cases': self.include_cases,
            'include_techniques': self.include_techniques,
            'include_theory': self.include_theory,
            'include_assessments': self.include_assessments,
            'focus_areas': self.get_focus_areas(),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

class StudyProgress(db.Model):
    """Modèle pour suivre les progrès d'apprentissage"""
    __tablename__ = 'study_progress'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, default=1)
    topic = db.Column(db.String(100), nullable=False)
    subtopic = db.Column(db.String(100))
    mastery_level = db.Column(db.Integer, default=0)  # 0-100
    last_studied = db.Column(db.Date)
    study_count = db.Column(db.Integer, default=0)
    average_rating = db.Column(db.Float)
    needs_review = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __init__(self, topic, subtopic=None, user_id=1):
        self.user_id = user_id
        self.topic = topic
        self.subtopic = subtopic
    
    def update_progress(self, difficulty_rating, usefulness_rating):
        """Met à jour les progrès basés sur les évaluations"""
        self.last_studied = date.today()
        self.study_count += 1
        
        # Calcul du niveau de maîtrise basé sur les évaluations
        if difficulty_rating and usefulness_rating:
            # Plus c'est facile et utile, plus la maîtrise augmente
            progress_increment = (6 - difficulty_rating) * usefulness_rating
            self.mastery_level = min(100, self.mastery_level + progress_increment)
            
            # Calcul de la moyenne des évaluations
            if self.average_rating:
                self.average_rating = (self.average_rating + usefulness_rating) / 2
            else:
                self.average_rating = usefulness_rating
        
        # Détermine si une révision est nécessaire
        days_since_study = (date.today() - self.last_studied).days if self.last_studied else 0
        self.needs_review = days_since_study > 7 and self.mastery_level < 80
    
    def to_dict(self):
        """Convertit l'objet en dictionnaire pour l'API"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'topic': self.topic,
            'subtopic': self.subtopic,
            'mastery_level': self.mastery_level,
            'last_studied': self.last_studied.isoformat() if self.last_studied else None,
            'study_count': self.study_count,
            'average_rating': self.average_rating,
            'needs_review': self.needs_review,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

