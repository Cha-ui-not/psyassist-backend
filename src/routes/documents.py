from flask import Blueprint, request, jsonify, current_app
from werkzeug.utils import secure_filename
import os
import uuid
from datetime import datetime
import PyPDF2
import io

from src.models.document import db, Document, ContentChunk, DocumentCategory

documents_bp = Blueprint('documents', __name__)

# Configuration pour l'upload de fichiers
ALLOWED_EXTENSIONS = {'pdf', 'txt', 'doc', 'docx'}
UPLOAD_FOLDER = 'documents'

def allowed_file(filename):
    """Vérifie si l'extension du fichier est autorisée"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_pdf_content(file_path):
    """Extrait le contenu textuel d'un fichier PDF"""
    try:
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            content = ""
            page_count = len(pdf_reader.pages)
            
            for page_num, page in enumerate(pdf_reader.pages):
                page_text = page.extract_text()
                content += f"--- PAGE {page_num + 1} ---\n{page_text}\n\n"
            
            return content, page_count
    except Exception as e:
        current_app.logger.error(f"Erreur lors de l'extraction PDF: {str(e)}")
        return None, 0

def create_content_chunks(document_id, content, chunk_size=1000):
    """Crée des chunks de contenu pour l'indexation"""
    chunks = []
    words = content.split()
    
    for i in range(0, len(words), chunk_size):
        chunk_words = words[i:i + chunk_size]
        chunk_content = ' '.join(chunk_words)
        
        chunk = ContentChunk(
            document_id=document_id,
            content=chunk_content,
            chunk_index=i // chunk_size,
            word_count=len(chunk_words)
        )
        chunks.append(chunk)
    
    return chunks

@documents_bp.route('/upload', methods=['POST'])
def upload_document():
    """Upload et traitement d'un nouveau document"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'Aucun fichier fourni'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'error': 'Aucun fichier sélectionné'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': 'Type de fichier non autorisé'}), 400
        
        # Métadonnées du formulaire
        title = request.form.get('title', file.filename)
        category = request.form.get('category', 'Non classé')
        subcategory = request.form.get('subcategory')
        
        # Génération d'un nom de fichier unique
        original_filename = secure_filename(file.filename)
        unique_filename = f"{uuid.uuid4()}_{original_filename}"
        
        # Création du dossier d'upload s'il n'existe pas
        upload_path = os.path.join(current_app.root_path, UPLOAD_FOLDER)
        os.makedirs(upload_path, exist_ok=True)
        
        # Sauvegarde du fichier
        file_path = os.path.join(upload_path, unique_filename)
        file.save(file_path)
        
        # Extraction du contenu
        content = None
        page_count = 0
        file_size = os.path.getsize(file_path)
        
        if original_filename.lower().endswith('.pdf'):
            content, page_count = extract_pdf_content(file_path)
        
        # Création de l'enregistrement en base
        document = Document(
            title=title,
            filename=unique_filename,
            original_filename=original_filename,
            category=category,
            subcategory=subcategory,
            file_size=file_size,
            page_count=page_count,
            content_extracted=content
        )
        
        db.session.add(document)
        db.session.commit()
        
        # Création des chunks de contenu si extraction réussie
        if content:
            chunks = create_content_chunks(document.id, content)
            for chunk in chunks:
                db.session.add(chunk)
            
            document.is_processed = True
            db.session.commit()
        
        return jsonify({
            'message': 'Document uploadé avec succès',
            'document': document.to_dict()
        }), 201
        
    except Exception as e:
        current_app.logger.error(f"Erreur lors de l'upload: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@documents_bp.route('/search', methods=['GET'])
def search_documents():
    """Recherche dans les documents"""
    try:
        query = request.args.get('q', '')
        category = request.args.get('category')
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 10))
        
        # Construction de la requête
        documents_query = Document.query
        
        if query:
            # Recherche dans le titre et le contenu
            documents_query = documents_query.filter(
                db.or_(
                    Document.title.contains(query),
                    Document.content_extracted.contains(query)
                )
            )
        
        if category:
            documents_query = documents_query.filter(Document.category == category)
        
        # Pagination
        documents = documents_query.paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        return jsonify({
            'documents': [doc.to_dict() for doc in documents.items],
            'total': documents.total,
            'pages': documents.pages,
            'current_page': page,
            'per_page': per_page
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur lors de la recherche: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@documents_bp.route('/search/content', methods=['GET'])
def search_content():
    """Recherche dans le contenu des chunks"""
    try:
        query = request.args.get('q', '')
        if not query:
            return jsonify({'error': 'Requête de recherche requise'}), 400
        
        # Recherche dans les chunks
        chunks = ContentChunk.query.filter(
            ContentChunk.content.contains(query)
        ).limit(20).all()
        
        results = []
        for chunk in chunks:
            result = chunk.to_dict()
            result['document'] = chunk.document.to_dict()
            # Mise en évidence du terme recherché
            content = chunk.content
            highlighted = content.replace(query, f"**{query}**")
            result['highlighted_content'] = highlighted
            results.append(result)
        
        return jsonify({
            'results': results,
            'total': len(results),
            'query': query
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur lors de la recherche de contenu: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@documents_bp.route('/', methods=['GET'])
def list_documents():
    """Liste tous les documents"""
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        category = request.args.get('category')
        
        query = Document.query
        if category:
            query = query.filter(Document.category == category)
        
        documents = query.paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        return jsonify({
            'documents': [doc.to_dict() for doc in documents.items],
            'total': documents.total,
            'pages': documents.pages,
            'current_page': page
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur lors de la liste des documents: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@documents_bp.route('/<int:document_id>', methods=['GET'])
def get_document(document_id):
    """Récupère un document spécifique"""
    try:
        document = Document.query.get_or_404(document_id)
        return jsonify(document.to_dict())
        
    except Exception as e:
        current_app.logger.error(f"Erreur lors de la récupération du document: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@documents_bp.route('/categories', methods=['GET'])
def get_categories():
    """Récupère toutes les catégories"""
    try:
        categories = DocumentCategory.query.filter(DocumentCategory.parent_id.is_(None)).all()
        return jsonify([cat.to_dict() for cat in categories])
        
    except Exception as e:
        current_app.logger.error(f"Erreur lors de la récupération des catégories: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@documents_bp.route('/categories', methods=['POST'])
def create_category():
    """Crée une nouvelle catégorie"""
    try:
        data = request.get_json()
        
        category = DocumentCategory(
            name=data['name'],
            description=data.get('description'),
            parent_id=data.get('parent_id'),
            color=data.get('color'),
            icon=data.get('icon')
        )
        
        db.session.add(category)
        db.session.commit()
        
        return jsonify({
            'message': 'Catégorie créée avec succès',
            'category': category.to_dict()
        }), 201
        
    except Exception as e:
        current_app.logger.error(f"Erreur lors de la création de catégorie: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@documents_bp.route('/stats', methods=['GET'])
def get_stats():
    """Statistiques de la base de connaissances"""
    try:
        total_documents = Document.query.count()
        processed_documents = Document.query.filter(Document.is_processed == True).count()
        total_chunks = ContentChunk.query.count()
        
        # Statistiques par catégorie
        categories_stats = db.session.query(
            Document.category,
            db.func.count(Document.id).label('count')
        ).group_by(Document.category).all()
        
        return jsonify({
            'total_documents': total_documents,
            'processed_documents': processed_documents,
            'total_chunks': total_chunks,
            'processing_rate': (processed_documents / total_documents * 100) if total_documents > 0 else 0,
            'categories_stats': [{'category': cat, 'count': count} for cat, count in categories_stats]
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur lors de la récupération des stats: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

