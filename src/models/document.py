from src.models.user import db
from datetime import datetime
import json

class Document(db.Model):
    """Modèle pour les documents de la base de connaissances"""
    __tablename__ = 'documents'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    category = db.Column(db.String(100))
    subcategory = db.Column(db.String(100))
    upload_date = db.Column(db.DateTime, default=datetime.utcnow)
    file_size = db.Column(db.Integer)
    page_count = db.Column(db.Integer)
    content_extracted = db.Column(db.Text)
    metadata_json = db.Column(db.Text)  # JSON string
    is_processed = db.Column(db.Boolean, default=False)
    
    # Relations
    content_chunks = db.relationship('ContentChunk', backref='document', lazy=True, cascade='all, delete-orphan')
    
    def __init__(self, title, filename, original_filename, category=None, subcategory=None, 
                 file_size=None, page_count=None, content_extracted=None, metadata=None):
        self.title = title
        self.filename = filename
        self.original_filename = original_filename
        self.category = category
        self.subcategory = subcategory
        self.file_size = file_size
        self.page_count = page_count
        self.content_extracted = content_extracted
        self.metadata_json = json.dumps(metadata) if metadata else None
    
    def get_metadata(self):
        """Retourne les métadonnées sous forme de dictionnaire"""
        if self.metadata_json:
            return json.loads(self.metadata_json)
        return {}
    
    def set_metadata(self, metadata_dict):
        """Définit les métadonnées à partir d'un dictionnaire"""
        self.metadata_json = json.dumps(metadata_dict)
    
    def to_dict(self):
        """Convertit l'objet en dictionnaire pour l'API"""
        return {
            'id': self.id,
            'title': self.title,
            'filename': self.filename,
            'original_filename': self.original_filename,
            'category': self.category,
            'subcategory': self.subcategory,
            'upload_date': self.upload_date.isoformat() if self.upload_date else None,
            'file_size': self.file_size,
            'page_count': self.page_count,
            'content_extracted': self.content_extracted,
            'metadata': self.get_metadata(),
            'is_processed': self.is_processed,
            'chunk_count': len(self.content_chunks)
        }

class ContentChunk(db.Model):
    """Modèle pour les extraits de contenu indexés"""
    __tablename__ = 'content_chunks'
    
    id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey('documents.id'), nullable=False)
    content = db.Column(db.Text, nullable=False)
    page_number = db.Column(db.Integer)
    chunk_index = db.Column(db.Integer)
    chunk_type = db.Column(db.String(50))  # 'paragraph', 'section', 'table', etc.
    word_count = db.Column(db.Integer)
    embedding = db.Column(db.LargeBinary)  # Pour les embeddings vectoriels
    
    def __init__(self, document_id, content, page_number=None, chunk_index=None, 
                 chunk_type='paragraph', word_count=None, embedding=None):
        self.document_id = document_id
        self.content = content
        self.page_number = page_number
        self.chunk_index = chunk_index
        self.chunk_type = chunk_type
        self.word_count = word_count or len(content.split())
        self.embedding = embedding
    
    def to_dict(self):
        """Convertit l'objet en dictionnaire pour l'API"""
        return {
            'id': self.id,
            'document_id': self.document_id,
            'content': self.content,
            'page_number': self.page_number,
            'chunk_index': self.chunk_index,
            'chunk_type': self.chunk_type,
            'word_count': self.word_count
        }

class DocumentCategory(db.Model):
    """Modèle pour les catégories de documents"""
    __tablename__ = 'document_categories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    description = db.Column(db.Text)
    parent_id = db.Column(db.Integer, db.ForeignKey('document_categories.id'))
    color = db.Column(db.String(7))  # Code couleur hex
    icon = db.Column(db.String(50))  # Nom de l'icône
    
    # Relations
    children = db.relationship('DocumentCategory', backref=db.backref('parent', remote_side=[id]))
    
    def __init__(self, name, description=None, parent_id=None, color=None, icon=None):
        self.name = name
        self.description = description
        self.parent_id = parent_id
        self.color = color
        self.icon = icon
    
    def to_dict(self):
        """Convertit l'objet en dictionnaire pour l'API"""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'parent_id': self.parent_id,
            'color': self.color,
            'icon': self.icon,
            'children': [child.to_dict() for child in self.children]
        }

