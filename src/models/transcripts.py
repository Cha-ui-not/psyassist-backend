from src.models.user import db
from datetime import datetime, date
import json

class Transcript(db.Model):
    """Modèle pour les transcriptions d'entretiens"""
    __tablename__ = 'transcripts'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    patient_id = db.Column(db.String(50))  # Identifiant anonymisé
    session_date = db.Column(db.Date)
    session_number = db.Column(db.Integer)
    duration_minutes = db.Column(db.Integer)
    transcript_text = db.Column(db.Text, nullable=False)
    source_type = db.Column(db.String(50), default='manual')  # 'manual', 'audio', 'video'
    is_analyzed = db.Column(db.Boolean, default=False)
    analysis_status = db.Column(db.String(50), default='pending')  # 'pending', 'processing', 'completed', 'error'
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relations
    analyses = db.relationship('TranscriptAnalysis', backref='transcript', lazy=True, cascade='all, delete-orphan')
    
    def __init__(self, title, transcript_text, patient_id=None, session_date=None, 
                 session_number=None, duration_minutes=None, source_type='manual'):
        self.title = title
        self.transcript_text = transcript_text
        self.patient_id = patient_id
        self.session_date = session_date
        self.session_number = session_number
        self.duration_minutes = duration_minutes
        self.source_type = source_type
    
    def to_dict(self):
        """Convertit l'objet en dictionnaire pour l'API"""
        return {
            'id': self.id,
            'title': self.title,
            'patient_id': self.patient_id,
            'session_date': self.session_date.isoformat() if self.session_date else None,
            'session_number': self.session_number,
            'duration_minutes': self.duration_minutes,
            'transcript_text': self.transcript_text,
            'source_type': self.source_type,
            'is_analyzed': self.is_analyzed,
            'analysis_status': self.analysis_status,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'analysis_count': len(self.analyses)
        }

class TranscriptAnalysis(db.Model):
    """Modèle pour les analyses de transcriptions"""
    __tablename__ = 'transcript_analyses'
    
    id = db.Column(db.Integer, primary_key=True)
    transcript_id = db.Column(db.Integer, db.ForeignKey('transcripts.id'), nullable=False)
    analysis_type = db.Column(db.String(100), nullable=False)  # 'communication_patterns', 'schemas', 'mentalization', etc.
    results = db.Column(db.Text)  # JSON avec les résultats d'analyse
    confidence_score = db.Column(db.Float)  # Score de confiance 0-1
    processing_time = db.Column(db.Float)  # Temps de traitement en secondes
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __init__(self, transcript_id, analysis_type, results, confidence_score=None, processing_time=None):
        self.transcript_id = transcript_id
        self.analysis_type = analysis_type
        self.results = json.dumps(results) if isinstance(results, dict) else results
        self.confidence_score = confidence_score
        self.processing_time = processing_time
    
    def get_results(self):
        """Retourne les résultats sous forme de dictionnaire"""
        if self.results:
            return json.loads(self.results)
        return {}
    
    def set_results(self, results_dict):
        """Définit les résultats à partir d'un dictionnaire"""
        self.results = json.dumps(results_dict)
    
    def to_dict(self):
        """Convertit l'objet en dictionnaire pour l'API"""
        return {
            'id': self.id,
            'transcript_id': self.transcript_id,
            'analysis_type': self.analysis_type,
            'results': self.get_results(),
            'confidence_score': self.confidence_score,
            'processing_time': self.processing_time,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class CommunicationPattern(db.Model):
    """Modèle pour les patterns de communication identifiés"""
    __tablename__ = 'communication_patterns'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)
    category = db.Column(db.String(100))  # 'verbal', 'non_verbal', 'emotional', etc.
    indicators = db.Column(db.Text)  # JSON array des indicateurs
    therapeutic_implications = db.Column(db.Text)
    intervention_suggestions = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __init__(self, name, description=None, category=None, indicators=None, 
                 therapeutic_implications=None, intervention_suggestions=None):
        self.name = name
        self.description = description
        self.category = category
        self.indicators = json.dumps(indicators) if indicators else None
        self.therapeutic_implications = therapeutic_implications
        self.intervention_suggestions = intervention_suggestions
    
    def get_indicators(self):
        """Retourne les indicateurs sous forme de liste"""
        if self.indicators:
            return json.loads(self.indicators)
        return []
    
    def set_indicators(self, indicators_list):
        """Définit les indicateurs à partir d'une liste"""
        self.indicators = json.dumps(indicators_list)
    
    def to_dict(self):
        """Convertit l'objet en dictionnaire pour l'API"""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'category': self.category,
            'indicators': self.get_indicators(),
            'therapeutic_implications': self.therapeutic_implications,
            'intervention_suggestions': self.intervention_suggestions,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class SchemaDetection(db.Model):
    """Modèle pour la détection de schémas dysfonctionnels"""
    __tablename__ = 'schema_detections'
    
    id = db.Column(db.Integer, primary_key=True)
    schema_name = db.Column(db.String(255), nullable=False)
    schema_domain = db.Column(db.String(100))  # Domaine de Young
    description = db.Column(db.Text)
    verbal_indicators = db.Column(db.Text)  # JSON array des indicateurs verbaux
    emotional_indicators = db.Column(db.Text)  # JSON array des indicateurs émotionnels
    behavioral_indicators = db.Column(db.Text)  # JSON array des indicateurs comportementaux
    intervention_strategies = db.Column(db.Text)  # JSON array des stratégies d'intervention
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __init__(self, schema_name, schema_domain=None, description=None, 
                 verbal_indicators=None, emotional_indicators=None, 
                 behavioral_indicators=None, intervention_strategies=None):
        self.schema_name = schema_name
        self.schema_domain = schema_domain
        self.description = description
        self.verbal_indicators = json.dumps(verbal_indicators) if verbal_indicators else None
        self.emotional_indicators = json.dumps(emotional_indicators) if emotional_indicators else None
        self.behavioral_indicators = json.dumps(behavioral_indicators) if behavioral_indicators else None
        self.intervention_strategies = json.dumps(intervention_strategies) if intervention_strategies else None
    
    def get_verbal_indicators(self):
        if self.verbal_indicators:
            return json.loads(self.verbal_indicators)
        return []
    
    def get_emotional_indicators(self):
        if self.emotional_indicators:
            return json.loads(self.emotional_indicators)
        return []
    
    def get_behavioral_indicators(self):
        if self.behavioral_indicators:
            return json.loads(self.behavioral_indicators)
        return []
    
    def get_intervention_strategies(self):
        if self.intervention_strategies:
            return json.loads(self.intervention_strategies)
        return []
    
    def to_dict(self):
        """Convertit l'objet en dictionnaire pour l'API"""
        return {
            'id': self.id,
            'schema_name': self.schema_name,
            'schema_domain': self.schema_domain,
            'description': self.description,
            'verbal_indicators': self.get_verbal_indicators(),
            'emotional_indicators': self.get_emotional_indicators(),
            'behavioral_indicators': self.get_behavioral_indicators(),
            'intervention_strategies': self.get_intervention_strategies(),
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class MentalizationMarker(db.Model):
    """Modèle pour les marqueurs de mentalisation"""
    __tablename__ = 'mentalization_markers'
    
    id = db.Column(db.Integer, primary_key=True)
    marker_type = db.Column(db.String(100), nullable=False)  # 'positive', 'negative', 'neutral'
    marker_name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)
    linguistic_patterns = db.Column(db.Text)  # JSON array des patterns linguistiques
    examples = db.Column(db.Text)  # JSON array d'exemples
    scoring_weight = db.Column(db.Float, default=1.0)  # Poids dans le calcul du score
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __init__(self, marker_type, marker_name, description=None, 
                 linguistic_patterns=None, examples=None, scoring_weight=1.0):
        self.marker_type = marker_type
        self.marker_name = marker_name
        self.description = description
        self.linguistic_patterns = json.dumps(linguistic_patterns) if linguistic_patterns else None
        self.examples = json.dumps(examples) if examples else None
        self.scoring_weight = scoring_weight
    
    def get_linguistic_patterns(self):
        if self.linguistic_patterns:
            return json.loads(self.linguistic_patterns)
        return []
    
    def get_examples(self):
        if self.examples:
            return json.loads(self.examples)
        return []
    
    def to_dict(self):
        """Convertit l'objet en dictionnaire pour l'API"""
        return {
            'id': self.id,
            'marker_type': self.marker_type,
            'marker_name': self.marker_name,
            'description': self.description,
            'linguistic_patterns': self.get_linguistic_patterns(),
            'examples': self.get_examples(),
            'scoring_weight': self.scoring_weight,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class AnalysisReport(db.Model):
    """Modèle pour les rapports d'analyse complets"""
    __tablename__ = 'analysis_reports'
    
    id = db.Column(db.Integer, primary_key=True)
    transcript_id = db.Column(db.Integer, db.ForeignKey('transcripts.id'), nullable=False)
    report_type = db.Column(db.String(100), default='comprehensive')
    summary = db.Column(db.Text)
    key_findings = db.Column(db.Text)  # JSON array des découvertes principales
    recommendations = db.Column(db.Text)  # JSON array des recommandations
    intervention_suggestions = db.Column(db.Text)  # JSON array des suggestions d'intervention
    follow_up_points = db.Column(db.Text)  # JSON array des points de suivi
    confidence_level = db.Column(db.String(50))  # 'low', 'medium', 'high'
    generated_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relations
    transcript = db.relationship('Transcript', backref='reports')
    
    def __init__(self, transcript_id, summary=None, key_findings=None, 
                 recommendations=None, intervention_suggestions=None, 
                 follow_up_points=None, confidence_level='medium'):
        self.transcript_id = transcript_id
        self.summary = summary
        self.key_findings = json.dumps(key_findings) if key_findings else None
        self.recommendations = json.dumps(recommendations) if recommendations else None
        self.intervention_suggestions = json.dumps(intervention_suggestions) if intervention_suggestions else None
        self.follow_up_points = json.dumps(follow_up_points) if follow_up_points else None
        self.confidence_level = confidence_level
    
    def get_key_findings(self):
        if self.key_findings:
            return json.loads(self.key_findings)
        return []
    
    def get_recommendations(self):
        if self.recommendations:
            return json.loads(self.recommendations)
        return []
    
    def get_intervention_suggestions(self):
        if self.intervention_suggestions:
            return json.loads(self.intervention_suggestions)
        return []
    
    def get_follow_up_points(self):
        if self.follow_up_points:
            return json.loads(self.follow_up_points)
        return []
    
    def to_dict(self):
        """Convertit l'objet en dictionnaire pour l'API"""
        return {
            'id': self.id,
            'transcript_id': self.transcript_id,
            'report_type': self.report_type,
            'summary': self.summary,
            'key_findings': self.get_key_findings(),
            'recommendations': self.get_recommendations(),
            'intervention_suggestions': self.get_intervention_suggestions(),
            'follow_up_points': self.get_follow_up_points(),
            'confidence_level': self.confidence_level,
            'generated_at': self.generated_at.isoformat() if self.generated_at else None
        }

