from flask import Blueprint, request, jsonify, current_app
from datetime import datetime, date, timedelta
import random
import openai
import os

from src.models.study import db, DailyStudyPage, StudyPreferences, StudyProgress
from src.models.document import Document, ContentChunk

study_bp = Blueprint('study', __name__)

# Configuration OpenAI
openai.api_key = os.getenv('OPENAI_API_KEY')
openai.api_base = os.getenv('OPENAI_API_BASE', 'https://api.openai.com/v1')

def generate_study_content(preferences, progress_data, available_documents):
    """Génère le contenu d'étude personnalisé avec l'IA"""
    try:
        # Préparation du contexte pour l'IA
        context = f"""
        Créer une page d'étude quotidienne pour une psychologue TCCCE débutante en CMP.
        
        Préférences:
        - Niveau: {preferences.difficulty_level}
        - Durée: {preferences.study_duration} minutes
        - Sujets préférés: {', '.join(preferences.get_preferred_topics())}
        - Domaines de focus: {', '.join(preferences.get_focus_areas())}
        
        Inclure:
        - Cas cliniques: {preferences.include_cases}
        - Techniques: {preferences.include_techniques}
        - Théorie: {preferences.include_theory}
        - Évaluations: {preferences.include_assessments}
        
        Progrès récents: {len(progress_data)} sujets étudiés
        Documents disponibles: {len(available_documents)} ressources
        
        Créer un contenu structuré avec:
        1. Un objectif d'apprentissage clair
        2. 2-3 concepts clés à retenir
        3. Un cas pratique ou exercice
        4. Des questions de réflexion
        5. Des ressources pour approfondir
        """
        
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Tu es un expert en formation psychologique TCCCE. Crée du contenu pédagogique adapté au niveau débutant en CMP."},
                {"role": "user", "content": context}
            ],
            max_tokens=1500,
            temperature=0.7
        )
        
        ai_content = response.choices[0].message.content
        
        # Structure du contenu généré
        content = {
            "objective": "Approfondir les techniques TCCCE en pratique clinique",
            "key_concepts": [],
            "practical_case": "",
            "reflection_questions": [],
            "resources": [],
            "ai_generated_content": ai_content,
            "estimated_duration": preferences.study_duration
        }
        
        return content
        
    except Exception as e:
        current_app.logger.error(f"Erreur génération IA: {str(e)}")
        # Contenu de fallback si l'IA n'est pas disponible
        return generate_fallback_content(preferences)

def generate_fallback_content(preferences):
    """Génère un contenu de base si l'IA n'est pas disponible"""
    topics = preferences.get_preferred_topics() or ['TCCCE', 'Évaluation', 'Techniques']
    selected_topic = random.choice(topics)
    
    content_templates = {
        'TCCCE': {
            "objective": "Maîtriser la technique de la flèche descendante",
            "key_concepts": [
                "Identification des pensées automatiques",
                "Exploration des croyances profondes",
                "Questionnement socratique"
            ],
            "practical_case": "Patient anxieux avant entretiens d'embauche",
            "reflection_questions": [
                "Comment identifier les pensées catastrophiques?",
                "Quelles questions poser pour explorer les croyances?",
                "Comment adapter la technique selon le patient?"
            ]
        },
        'ACT': {
            "objective": "Comprendre les processus de défusion cognitive",
            "key_concepts": [
                "Relation aux pensées vs contenu des pensées",
                "Techniques de défusion",
                "Engagement vers les valeurs"
            ],
            "practical_case": "Patient évitant les situations sociales",
            "reflection_questions": [
                "Comment expliquer la défusion cognitive?",
                "Quels exercices proposer?",
                "Comment lier défusion et valeurs?"
            ]
        }
    }
    
    template = content_templates.get(selected_topic, content_templates['TCCCE'])
    template["estimated_duration"] = preferences.study_duration
    template["resources"] = ["Documents de la base de connaissances", "Guides pratiques intégrés"]
    
    return template

@study_bp.route('/today', methods=['GET'])
def get_today_study_page():
    """Récupère la page d'étude du jour"""
    try:
        today = date.today()
        study_page = DailyStudyPage.query.filter_by(date=today).first()
        
        if not study_page:
            # Génération automatique si pas de page pour aujourd'hui
            study_page = generate_daily_study_page(today)
        
        return jsonify(study_page.to_dict())
        
    except Exception as e:
        current_app.logger.error(f"Erreur récupération page du jour: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@study_bp.route('/generate', methods=['POST'])
def generate_daily_study_page(target_date=None):
    """Génère une nouvelle page d'étude"""
    try:
        if target_date is None:
            target_date = date.today()
        
        # Récupération des préférences utilisateur
        preferences = StudyPreferences.query.filter_by(user_id=1).first()
        if not preferences:
            # Création de préférences par défaut
            preferences = StudyPreferences(
                preferred_topics=['TCCCE', 'Thérapie des Schémas', 'Mentalisation'],
                difficulty_level='intermediate',
                study_duration=30,
                focus_areas=['Techniques pratiques', 'Cas cliniques']
            )
            db.session.add(preferences)
            db.session.commit()
        
        # Récupération des progrès récents
        progress_data = StudyProgress.query.filter_by(user_id=1).all()
        
        # Récupération des documents disponibles
        available_documents = Document.query.filter_by(is_processed=True).limit(10).all()
        
        # Génération du contenu
        content = generate_study_content(preferences, progress_data, available_documents)
        
        # Création de la page d'étude
        title = f"Étude du {target_date.strftime('%d/%m/%Y')}"
        study_page = DailyStudyPage(
            date=target_date,
            title=title,
            content=content
        )
        study_page.is_generated = True
        
        db.session.add(study_page)
        db.session.commit()
        
        return jsonify({
            'message': 'Page d\'étude générée avec succès',
            'study_page': study_page.to_dict()
        }), 201
        
    except Exception as e:
        current_app.logger.error(f"Erreur génération page d'étude: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@study_bp.route('/<int:page_id>/complete', methods=['POST'])
def complete_study_page(page_id):
    """Marque une page d'étude comme terminée"""
    try:
        data = request.get_json()
        study_page = DailyStudyPage.query.get_or_404(page_id)
        
        study_page.mark_completed(
            user_notes=data.get('notes'),
            difficulty_rating=data.get('difficulty_rating'),
            usefulness_rating=data.get('usefulness_rating')
        )
        
        # Mise à jour des progrès
        content = study_page.get_content()
        if 'key_concepts' in content:
            for concept in content['key_concepts']:
                progress = StudyProgress.query.filter_by(
                    user_id=1, topic=concept
                ).first()
                
                if not progress:
                    progress = StudyProgress(topic=concept)
                    db.session.add(progress)
                
                progress.update_progress(
                    data.get('difficulty_rating'),
                    data.get('usefulness_rating')
                )
        
        db.session.commit()
        
        return jsonify({
            'message': 'Page d\'étude marquée comme terminée',
            'study_page': study_page.to_dict()
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur completion page d'étude: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@study_bp.route('/preferences', methods=['GET'])
def get_study_preferences():
    """Récupère les préférences d'étude"""
    try:
        preferences = StudyPreferences.query.filter_by(user_id=1).first()
        if not preferences:
            return jsonify({'message': 'Aucune préférence trouvée'}), 404
        
        return jsonify(preferences.to_dict())
        
    except Exception as e:
        current_app.logger.error(f"Erreur récupération préférences: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@study_bp.route('/preferences', methods=['POST'])
def update_study_preferences():
    """Met à jour les préférences d'étude"""
    try:
        data = request.get_json()
        preferences = StudyPreferences.query.filter_by(user_id=1).first()
        
        if not preferences:
            preferences = StudyPreferences(user_id=1)
            db.session.add(preferences)
        
        # Mise à jour des champs
        for field in ['difficulty_level', 'study_duration', 'include_cases', 
                     'include_techniques', 'include_theory', 'include_assessments']:
            if field in data:
                setattr(preferences, field, data[field])
        
        if 'preferred_topics' in data:
            preferences.set_preferred_topics(data['preferred_topics'])
        
        if 'focus_areas' in data:
            preferences.set_focus_areas(data['focus_areas'])
        
        if 'preferred_time' in data:
            time_str = data['preferred_time']
            preferences.preferred_time = datetime.strptime(time_str, '%H:%M').time()
        
        db.session.commit()
        
        return jsonify({
            'message': 'Préférences mises à jour avec succès',
            'preferences': preferences.to_dict()
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur mise à jour préférences: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@study_bp.route('/progress', methods=['GET'])
def get_study_progress():
    """Récupère les progrès d'apprentissage"""
    try:
        progress_list = StudyProgress.query.filter_by(user_id=1).all()
        
        # Statistiques globales
        total_topics = len(progress_list)
        mastered_topics = len([p for p in progress_list if p.mastery_level >= 80])
        needs_review = len([p for p in progress_list if p.needs_review])
        
        return jsonify({
            'progress': [p.to_dict() for p in progress_list],
            'stats': {
                'total_topics': total_topics,
                'mastered_topics': mastered_topics,
                'needs_review': needs_review,
                'mastery_rate': (mastered_topics / total_topics * 100) if total_topics > 0 else 0
            }
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur récupération progrès: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@study_bp.route('/history', methods=['GET'])
def get_study_history():
    """Récupère l'historique des pages d'étude"""
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 10))
        
        study_pages = DailyStudyPage.query.order_by(
            DailyStudyPage.date.desc()
        ).paginate(page=page, per_page=per_page, error_out=False)
        
        return jsonify({
            'study_pages': [page.to_dict() for page in study_pages.items],
            'total': study_pages.total,
            'pages': study_pages.pages,
            'current_page': page
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur récupération historique: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@study_bp.route('/schedule', methods=['POST'])
def schedule_daily_generation():
    """Programme la génération automatique quotidienne"""
    try:
        data = request.get_json()
        time_str = data.get('time', '08:00')  # Heure par défaut: 8h00
        
        # Mise à jour des préférences avec l'heure souhaitée
        preferences = StudyPreferences.query.filter_by(user_id=1).first()
        if preferences:
            preferences.preferred_time = datetime.strptime(time_str, '%H:%M').time()
            db.session.commit()
        
        return jsonify({
            'message': f'Génération automatique programmée pour {time_str}',
            'scheduled_time': time_str
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur programmation génération: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@study_bp.route('/stats', methods=['GET'])
def get_study_stats():
    """Statistiques d'étude globales"""
    try:
        # Statistiques des pages d'étude
        total_pages = DailyStudyPage.query.count()
        completed_pages = DailyStudyPage.query.filter_by(is_completed=True).count()
        
        # Statistiques des 30 derniers jours
        thirty_days_ago = date.today() - timedelta(days=30)
        recent_pages = DailyStudyPage.query.filter(
            DailyStudyPage.date >= thirty_days_ago
        ).count()
        
        # Moyenne des évaluations
        avg_difficulty = db.session.query(
            db.func.avg(DailyStudyPage.difficulty_rating)
        ).filter(DailyStudyPage.difficulty_rating.isnot(None)).scalar()
        
        avg_usefulness = db.session.query(
            db.func.avg(DailyStudyPage.usefulness_rating)
        ).filter(DailyStudyPage.usefulness_rating.isnot(None)).scalar()
        
        return jsonify({
            'total_pages': total_pages,
            'completed_pages': completed_pages,
            'completion_rate': (completed_pages / total_pages * 100) if total_pages > 0 else 0,
            'recent_pages_30d': recent_pages,
            'average_difficulty': round(avg_difficulty, 1) if avg_difficulty else None,
            'average_usefulness': round(avg_usefulness, 1) if avg_usefulness else None
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur récupération statistiques: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

