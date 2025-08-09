from flask import Blueprint, request, jsonify, current_app
from datetime import datetime, date
import re
import openai
import os

from src.models.reports import (
    db, ReportTemplate, ClinicalReport, WritingSuggestion, 
    DeontologyCheck, ReportVersion
)

reports_bp = Blueprint('reports', __name__)

# Configuration OpenAI
openai.api_key = os.getenv('OPENAI_API_KEY')
openai.api_base = os.getenv('OPENAI_API_BASE', 'https://api.openai.com/v1')

def generate_writing_suggestions(text, context):
    """Génère des suggestions d'écriture basées sur le contexte"""
    try:
        # Recherche de suggestions existantes basées sur les mots-clés
        words = text.lower().split()
        suggestions = []
        
        # Recherche dans la base de suggestions
        db_suggestions = WritingSuggestion.query.filter(
            WritingSuggestion.context == context,
            WritingSuggestion.is_active == True
        ).all()
        
        for suggestion in db_suggestions:
            keywords = suggestion.get_trigger_keywords()
            if any(keyword.lower() in text.lower() for keyword in keywords):
                suggestions.append(suggestion.to_dict())
                suggestion.increment_usage()
        
        # Génération IA si peu de suggestions trouvées
        if len(suggestions) < 3:
            ai_suggestions = generate_ai_suggestions(text, context)
            suggestions.extend(ai_suggestions)
        
        db.session.commit()
        return suggestions[:5]  # Limite à 5 suggestions
        
    except Exception as e:
        current_app.logger.error(f"Erreur génération suggestions: {str(e)}")
        return []

def generate_ai_suggestions(text, context):
    """Génère des suggestions avec l'IA"""
    try:
        prompt = f"""
        Contexte: {context}
        Texte en cours: {text}
        
        Génère 3 suggestions d'amélioration pour ce texte clinique en psychologie TCCCE:
        1. Suggestions de formulation plus précise
        2. Ajouts de détails cliniques pertinents
        3. Respect de la déontologie
        
        Format: Liste de suggestions courtes et pratiques.
        """
        
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Tu es un expert en rédaction clinique psychologique TCCCE."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=500,
            temperature=0.7
        )
        
        ai_text = response.choices[0].message.content
        # Parse les suggestions de l'IA
        suggestions = []
        for line in ai_text.split('\n'):
            if line.strip() and not line.startswith('#'):
                suggestions.append({
                    'id': 'ai_' + str(hash(line)),
                    'context': context,
                    'suggestion_text': line.strip(),
                    'category': 'IA',
                    'priority': 3
                })
        
        return suggestions
        
    except Exception as e:
        current_app.logger.error(f"Erreur IA suggestions: {str(e)}")
        return []

def check_deontology(text):
    """Vérifie le respect de la déontologie dans le texte"""
    issues = []
    
    # Récupération des règles de déontologie
    rules = DeontologyCheck.query.filter_by(is_active=True).all()
    
    for rule in rules:
        pattern = rule.check_pattern
        
        # Vérification par regex ou mots-clés
        if re.search(pattern, text, re.IGNORECASE):
            issues.append({
                'rule_name': rule.rule_name,
                'severity': rule.severity,
                'description': rule.rule_description,
                'suggestion': rule.suggestion
            })
    
    return issues

@reports_bp.route('/templates', methods=['GET'])
def get_templates():
    """Récupère tous les templates de rapports"""
    try:
        template_type = request.args.get('type')
        
        query = ReportTemplate.query.filter_by(is_active=True)
        if template_type:
            query = query.filter_by(type=template_type)
        
        templates = query.all()
        
        return jsonify({
            'templates': [template.to_dict() for template in templates]
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur récupération templates: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@reports_bp.route('/templates', methods=['POST'])
def create_template():
    """Crée un nouveau template"""
    try:
        data = request.get_json()
        
        template = ReportTemplate(
            name=data['name'],
            type=data['type'],
            template_content=data['template_content'],
            description=data.get('description')
        )
        
        if data.get('is_default'):
            # Désactiver les autres templates par défaut du même type
            ReportTemplate.query.filter_by(
                type=data['type'], is_default=True
            ).update({'is_default': False})
            template.is_default = True
        
        db.session.add(template)
        db.session.commit()
        
        return jsonify({
            'message': 'Template créé avec succès',
            'template': template.to_dict()
        }), 201
        
    except Exception as e:
        current_app.logger.error(f"Erreur création template: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@reports_bp.route('/create', methods=['POST'])
def create_report():
    """Crée un nouveau rapport"""
    try:
        data = request.get_json()
        
        report = ClinicalReport(
            title=data['title'],
            type=data['type'],
            patient_id=data.get('patient_id'),
            session_date=datetime.strptime(data['session_date'], '%Y-%m-%d').date() if data.get('session_date') else None,
            template_id=data.get('template_id'),
            content=data.get('content', {})
        )
        
        if data.get('tags'):
            report.set_tags(data['tags'])
        
        db.session.add(report)
        db.session.commit()
        
        # Création de la première version
        version = ReportVersion(
            report_id=report.id,
            version_number=1,
            content_snapshot=report.content,
            change_summary="Création initiale"
        )
        db.session.add(version)
        db.session.commit()
        
        return jsonify({
            'message': 'Rapport créé avec succès',
            'report': report.to_dict()
        }), 201
        
    except Exception as e:
        current_app.logger.error(f"Erreur création rapport: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@reports_bp.route('/<int:report_id>', methods=['GET'])
def get_report(report_id):
    """Récupère un rapport spécifique"""
    try:
        report = ClinicalReport.query.get_or_404(report_id)
        return jsonify(report.to_dict())
        
    except Exception as e:
        current_app.logger.error(f"Erreur récupération rapport: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@reports_bp.route('/<int:report_id>', methods=['PUT'])
def update_report(report_id):
    """Met à jour un rapport"""
    try:
        data = request.get_json()
        report = ClinicalReport.query.get_or_404(report_id)
        
        # Sauvegarde de l'ancienne version
        old_content = report.content
        
        # Mise à jour des champs
        for field in ['title', 'content', 'notes', 'status']:
            if field in data:
                if field == 'content':
                    report.set_content(data[field])
                else:
                    setattr(report, field, data[field])
        
        if 'tags' in data:
            report.set_tags(data['tags'])
        
        if 'session_date' in data:
            report.session_date = datetime.strptime(data['session_date'], '%Y-%m-%d').date()
        
        # Création d'une nouvelle version si le contenu a changé
        if old_content != report.content:
            last_version = ReportVersion.query.filter_by(
                report_id=report_id
            ).order_by(ReportVersion.version_number.desc()).first()
            
            new_version_number = (last_version.version_number + 1) if last_version else 1
            
            version = ReportVersion(
                report_id=report_id,
                version_number=new_version_number,
                content_snapshot=report.content,
                change_summary=data.get('change_summary', 'Modification du contenu')
            )
            db.session.add(version)
        
        db.session.commit()
        
        return jsonify({
            'message': 'Rapport mis à jour avec succès',
            'report': report.to_dict()
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur mise à jour rapport: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@reports_bp.route('/', methods=['GET'])
def list_reports():
    """Liste tous les rapports"""
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        report_type = request.args.get('type')
        status = request.args.get('status')
        patient_id = request.args.get('patient_id')
        
        query = ClinicalReport.query
        
        if report_type:
            query = query.filter_by(type=report_type)
        if status:
            query = query.filter_by(status=status)
        if patient_id:
            query = query.filter_by(patient_id=patient_id)
        
        reports = query.order_by(
            ClinicalReport.updated_at.desc()
        ).paginate(page=page, per_page=per_page, error_out=False)
        
        return jsonify({
            'reports': [report.to_dict() for report in reports.items],
            'total': reports.total,
            'pages': reports.pages,
            'current_page': page
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur liste rapports: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@reports_bp.route('/suggestions', methods=['POST'])
def get_writing_suggestions():
    """Obtient des suggestions d'écriture"""
    try:
        data = request.get_json()
        text = data.get('text', '')
        context = data.get('context', 'general')
        
        suggestions = generate_writing_suggestions(text, context)
        
        return jsonify({
            'suggestions': suggestions,
            'count': len(suggestions)
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur suggestions écriture: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@reports_bp.route('/deontology-check', methods=['POST'])
def check_deontology_compliance():
    """Vérifie la conformité déontologique"""
    try:
        data = request.get_json()
        text = data.get('text', '')
        
        issues = check_deontology(text)
        
        return jsonify({
            'issues': issues,
            'is_compliant': len(issues) == 0,
            'issue_count': len(issues)
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur vérification déontologie: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@reports_bp.route('/<int:report_id>/versions', methods=['GET'])
def get_report_versions(report_id):
    """Récupère l'historique des versions d'un rapport"""
    try:
        versions = ReportVersion.query.filter_by(
            report_id=report_id
        ).order_by(ReportVersion.version_number.desc()).all()
        
        return jsonify({
            'versions': [version.to_dict() for version in versions]
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur récupération versions: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@reports_bp.route('/export/<int:report_id>', methods=['GET'])
def export_report(report_id):
    """Exporte un rapport en format PDF ou Word"""
    try:
        report = ClinicalReport.query.get_or_404(report_id)
        format_type = request.args.get('format', 'pdf')
        
        # TODO: Implémenter l'export PDF/Word
        # Pour l'instant, retourne le contenu JSON
        
        return jsonify({
            'message': f'Export {format_type} préparé',
            'report': report.to_dict(),
            'format': format_type
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur export rapport: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@reports_bp.route('/stats', methods=['GET'])
def get_reports_stats():
    """Statistiques des rapports"""
    try:
        # Statistiques générales
        total_reports = ClinicalReport.query.count()
        draft_reports = ClinicalReport.query.filter_by(status='draft').count()
        completed_reports = ClinicalReport.query.filter_by(status='completed').count()
        
        # Statistiques par type
        type_stats = db.session.query(
            ClinicalReport.type,
            db.func.count(ClinicalReport.id).label('count')
        ).group_by(ClinicalReport.type).all()
        
        # Activité récente (30 derniers jours)
        from datetime import timedelta
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent_reports = ClinicalReport.query.filter(
            ClinicalReport.created_at >= thirty_days_ago
        ).count()
        
        return jsonify({
            'total_reports': total_reports,
            'draft_reports': draft_reports,
            'completed_reports': completed_reports,
            'completion_rate': (completed_reports / total_reports * 100) if total_reports > 0 else 0,
            'type_stats': [{'type': t, 'count': c} for t, c in type_stats],
            'recent_reports_30d': recent_reports
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur statistiques rapports: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

