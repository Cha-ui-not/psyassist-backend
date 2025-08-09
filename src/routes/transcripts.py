from flask import Blueprint, request, jsonify, current_app
from datetime import datetime, date
import re
import time
import openai
import os
from collections import Counter

from src.models.transcripts import (
    db, Transcript, TranscriptAnalysis, CommunicationPattern, 
    SchemaDetection, MentalizationMarker, AnalysisReport
)

transcripts_bp = Blueprint('transcripts', __name__)

# Configuration OpenAI
openai.api_key = os.getenv('OPENAI_API_KEY')
openai.api_base = os.getenv('OPENAI_API_BASE', 'https://api.openai.com/v1')

def analyze_communication_patterns(transcript_text):
    """Analyse les patterns de communication dans la transcription"""
    start_time = time.time()
    
    # Récupération des patterns connus
    patterns = CommunicationPattern.query.filter_by(is_active=True).all()
    
    detected_patterns = []
    
    for pattern in patterns:
        indicators = pattern.get_indicators()
        pattern_score = 0
        matches = []
        
        for indicator in indicators:
            # Recherche des indicateurs dans le texte
            regex_pattern = r'\b' + re.escape(indicator.lower()) + r'\b'
            found_matches = re.findall(regex_pattern, transcript_text.lower())
            if found_matches:
                pattern_score += len(found_matches)
                matches.extend(found_matches)
        
        if pattern_score > 0:
            detected_patterns.append({
                'pattern_id': pattern.id,
                'pattern_name': pattern.name,
                'category': pattern.category,
                'score': pattern_score,
                'matches': matches,
                'therapeutic_implications': pattern.therapeutic_implications,
                'intervention_suggestions': pattern.intervention_suggestions
            })
    
    # Tri par score décroissant
    detected_patterns.sort(key=lambda x: x['score'], reverse=True)
    
    processing_time = time.time() - start_time
    
    return {
        'detected_patterns': detected_patterns[:10],  # Top 10
        'total_patterns_found': len(detected_patterns),
        'processing_time': processing_time,
        'confidence_score': min(1.0, len(detected_patterns) / 5)  # Score basé sur le nombre de patterns
    }

def analyze_schemas(transcript_text):
    """Analyse les schémas dysfonctionnels dans la transcription"""
    start_time = time.time()
    
    # Récupération des schémas connus
    schemas = SchemaDetection.query.filter_by(is_active=True).all()
    
    detected_schemas = []
    
    for schema in schemas:
        schema_score = 0
        evidence = {
            'verbal': [],
            'emotional': [],
            'behavioral': []
        }
        
        # Analyse des indicateurs verbaux
        for indicator in schema.get_verbal_indicators():
            if indicator.lower() in transcript_text.lower():
                schema_score += 2
                evidence['verbal'].append(indicator)
        
        # Analyse des indicateurs émotionnels
        for indicator in schema.get_emotional_indicators():
            if indicator.lower() in transcript_text.lower():
                schema_score += 1.5
                evidence['emotional'].append(indicator)
        
        # Analyse des indicateurs comportementaux
        for indicator in schema.get_behavioral_indicators():
            if indicator.lower() in transcript_text.lower():
                schema_score += 1
                evidence['behavioral'].append(indicator)
        
        if schema_score > 0:
            detected_schemas.append({
                'schema_id': schema.id,
                'schema_name': schema.schema_name,
                'schema_domain': schema.schema_domain,
                'score': schema_score,
                'evidence': evidence,
                'intervention_strategies': schema.get_intervention_strategies()
            })
    
    # Tri par score décroissant
    detected_schemas.sort(key=lambda x: x['score'], reverse=True)
    
    processing_time = time.time() - start_time
    
    return {
        'detected_schemas': detected_schemas[:5],  # Top 5
        'total_schemas_found': len(detected_schemas),
        'processing_time': processing_time,
        'confidence_score': min(1.0, len(detected_schemas) / 3)
    }

def analyze_mentalization(transcript_text):
    """Analyse la capacité de mentalisation dans la transcription"""
    start_time = time.time()
    
    # Récupération des marqueurs de mentalisation
    markers = MentalizationMarker.query.filter_by(is_active=True).all()
    
    positive_score = 0
    negative_score = 0
    detected_markers = []
    
    for marker in markers:
        patterns = marker.get_linguistic_patterns()
        marker_count = 0
        
        for pattern in patterns:
            matches = len(re.findall(pattern.lower(), transcript_text.lower()))
            marker_count += matches
        
        if marker_count > 0:
            weighted_score = marker_count * marker.scoring_weight
            
            if marker.marker_type == 'positive':
                positive_score += weighted_score
            elif marker.marker_type == 'negative':
                negative_score += weighted_score
            
            detected_markers.append({
                'marker_id': marker.id,
                'marker_name': marker.marker_name,
                'marker_type': marker.marker_type,
                'count': marker_count,
                'weighted_score': weighted_score,
                'examples': marker.get_examples()
            })
    
    # Calcul du score global de mentalisation
    total_score = positive_score - negative_score
    max_possible_score = len([m for m in markers if m.marker_type == 'positive']) * 5
    
    mentalization_score = max(0, min(100, (total_score / max_possible_score) * 100)) if max_possible_score > 0 else 50
    
    processing_time = time.time() - start_time
    
    return {
        'mentalization_score': round(mentalization_score, 1),
        'positive_score': positive_score,
        'negative_score': negative_score,
        'detected_markers': detected_markers,
        'interpretation': get_mentalization_interpretation(mentalization_score),
        'processing_time': processing_time,
        'confidence_score': min(1.0, len(detected_markers) / 10)
    }

def get_mentalization_interpretation(score):
    """Interprète le score de mentalisation"""
    if score >= 80:
        return {
            'level': 'Élevé',
            'description': 'Capacité de mentalisation bien développée',
            'implications': 'Bon pronostic thérapeutique, capacité d\'insight préservée'
        }
    elif score >= 60:
        return {
            'level': 'Modéré',
            'description': 'Capacité de mentalisation présente mais perfectible',
            'implications': 'Travail sur la mentalisation recommandé'
        }
    elif score >= 40:
        return {
            'level': 'Faible',
            'description': 'Difficultés de mentalisation significatives',
            'implications': 'Intervention ciblée sur la mentalisation nécessaire'
        }
    else:
        return {
            'level': 'Très faible',
            'description': 'Capacité de mentalisation très limitée',
            'implications': 'Travail préalable sur la mentalisation indispensable'
        }

def generate_ai_analysis(transcript_text):
    """Génère une analyse complémentaire avec l'IA"""
    try:
        prompt = f"""
        Analyse cette transcription d'entretien psychologique en tant qu'expert TCCCE:
        
        Transcription: {transcript_text[:2000]}...
        
        Fournis une analyse structurée incluant:
        1. Thèmes principaux abordés
        2. Émotions dominantes exprimées
        3. Mécanismes de défense observés
        4. Suggestions d'interventions thérapeutiques
        5. Points d'attention pour les prochaines séances
        
        Reste factuel et professionnel.
        """
        
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "Tu es un psychologue expert en TCCCE spécialisé dans l'analyse de transcriptions."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=1000,
            temperature=0.3
        )
        
        return response.choices[0].message.content
        
    except Exception as e:
        current_app.logger.error(f"Erreur analyse IA: {str(e)}")
        return "Analyse IA non disponible"

@transcripts_bp.route('/upload', methods=['POST'])
def upload_transcript():
    """Upload et création d'une nouvelle transcription"""
    try:
        data = request.get_json()
        
        transcript = Transcript(
            title=data['title'],
            transcript_text=data['transcript_text'],
            patient_id=data.get('patient_id'),
            session_date=datetime.strptime(data['session_date'], '%Y-%m-%d').date() if data.get('session_date') else None,
            session_number=data.get('session_number'),
            duration_minutes=data.get('duration_minutes'),
            source_type=data.get('source_type', 'manual')
        )
        
        if data.get('notes'):
            transcript.notes = data['notes']
        
        db.session.add(transcript)
        db.session.commit()
        
        return jsonify({
            'message': 'Transcription uploadée avec succès',
            'transcript': transcript.to_dict()
        }), 201
        
    except Exception as e:
        current_app.logger.error(f"Erreur upload transcription: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@transcripts_bp.route('/<int:transcript_id>/analyze', methods=['POST'])
def analyze_transcript(transcript_id):
    """Lance l'analyse complète d'une transcription"""
    try:
        transcript = Transcript.query.get_or_404(transcript_id)
        transcript.analysis_status = 'processing'
        db.session.commit()
        
        analysis_results = {}
        
        # Analyse des patterns de communication
        comm_analysis = analyze_communication_patterns(transcript.transcript_text)
        analysis_results['communication_patterns'] = comm_analysis
        
        # Sauvegarde de l'analyse des patterns
        comm_analysis_record = TranscriptAnalysis(
            transcript_id=transcript_id,
            analysis_type='communication_patterns',
            results=comm_analysis,
            confidence_score=comm_analysis['confidence_score'],
            processing_time=comm_analysis['processing_time']
        )
        db.session.add(comm_analysis_record)
        
        # Analyse des schémas
        schema_analysis = analyze_schemas(transcript.transcript_text)
        analysis_results['schemas'] = schema_analysis
        
        # Sauvegarde de l'analyse des schémas
        schema_analysis_record = TranscriptAnalysis(
            transcript_id=transcript_id,
            analysis_type='schemas',
            results=schema_analysis,
            confidence_score=schema_analysis['confidence_score'],
            processing_time=schema_analysis['processing_time']
        )
        db.session.add(schema_analysis_record)
        
        # Analyse de la mentalisation
        mental_analysis = analyze_mentalization(transcript.transcript_text)
        analysis_results['mentalization'] = mental_analysis
        
        # Sauvegarde de l'analyse de mentalisation
        mental_analysis_record = TranscriptAnalysis(
            transcript_id=transcript_id,
            analysis_type='mentalization',
            results=mental_analysis,
            confidence_score=mental_analysis['confidence_score'],
            processing_time=mental_analysis['processing_time']
        )
        db.session.add(mental_analysis_record)
        
        # Analyse IA complémentaire
        ai_analysis = generate_ai_analysis(transcript.transcript_text)
        analysis_results['ai_insights'] = ai_analysis
        
        # Génération du rapport complet
        report = AnalysisReport(
            transcript_id=transcript_id,
            summary=ai_analysis[:500] + "..." if len(ai_analysis) > 500 else ai_analysis,
            key_findings=[
                f"Patterns de communication: {len(comm_analysis['detected_patterns'])} détectés",
                f"Schémas dysfonctionnels: {len(schema_analysis['detected_schemas'])} identifiés",
                f"Score de mentalisation: {mental_analysis['mentalization_score']}/100"
            ],
            recommendations=[
                "Approfondir l'exploration des patterns identifiés",
                "Travailler sur les schémas dysfonctionnels détectés",
                "Renforcer la capacité de mentalisation si nécessaire"
            ]
        )
        db.session.add(report)
        
        # Mise à jour du statut
        transcript.is_analyzed = True
        transcript.analysis_status = 'completed'
        
        db.session.commit()
        
        return jsonify({
            'message': 'Analyse terminée avec succès',
            'transcript_id': transcript_id,
            'analysis_results': analysis_results,
            'report_id': report.id
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur analyse transcription: {str(e)}")
        # Mise à jour du statut d'erreur
        transcript = Transcript.query.get(transcript_id)
        if transcript:
            transcript.analysis_status = 'error'
            db.session.commit()
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@transcripts_bp.route('/', methods=['GET'])
def list_transcripts():
    """Liste toutes les transcriptions"""
    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 20))
        patient_id = request.args.get('patient_id')
        status = request.args.get('status')
        
        query = Transcript.query
        
        if patient_id:
            query = query.filter_by(patient_id=patient_id)
        if status:
            query = query.filter_by(analysis_status=status)
        
        transcripts = query.order_by(
            Transcript.session_date.desc().nullslast(),
            Transcript.created_at.desc()
        ).paginate(page=page, per_page=per_page, error_out=False)
        
        return jsonify({
            'transcripts': [t.to_dict() for t in transcripts.items],
            'total': transcripts.total,
            'pages': transcripts.pages,
            'current_page': page
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur liste transcriptions: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@transcripts_bp.route('/<int:transcript_id>', methods=['GET'])
def get_transcript(transcript_id):
    """Récupère une transcription spécifique"""
    try:
        transcript = Transcript.query.get_or_404(transcript_id)
        return jsonify(transcript.to_dict())
        
    except Exception as e:
        current_app.logger.error(f"Erreur récupération transcription: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@transcripts_bp.route('/<int:transcript_id>/analyses', methods=['GET'])
def get_transcript_analyses(transcript_id):
    """Récupère toutes les analyses d'une transcription"""
    try:
        analyses = TranscriptAnalysis.query.filter_by(
            transcript_id=transcript_id
        ).order_by(TranscriptAnalysis.created_at.desc()).all()
        
        return jsonify({
            'analyses': [analysis.to_dict() for analysis in analyses]
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur récupération analyses: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@transcripts_bp.route('/<int:transcript_id>/report', methods=['GET'])
def get_analysis_report(transcript_id):
    """Récupère le rapport d'analyse d'une transcription"""
    try:
        report = AnalysisReport.query.filter_by(
            transcript_id=transcript_id
        ).order_by(AnalysisReport.generated_at.desc()).first()
        
        if not report:
            return jsonify({'error': 'Aucun rapport trouvé'}), 404
        
        return jsonify(report.to_dict())
        
    except Exception as e:
        current_app.logger.error(f"Erreur récupération rapport: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@transcripts_bp.route('/patterns', methods=['GET'])
def get_communication_patterns():
    """Récupère tous les patterns de communication"""
    try:
        patterns = CommunicationPattern.query.filter_by(is_active=True).all()
        return jsonify({
            'patterns': [pattern.to_dict() for pattern in patterns]
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur récupération patterns: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@transcripts_bp.route('/schemas', methods=['GET'])
def get_schema_detections():
    """Récupère tous les schémas de détection"""
    try:
        schemas = SchemaDetection.query.filter_by(is_active=True).all()
        return jsonify({
            'schemas': [schema.to_dict() for schema in schemas]
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur récupération schémas: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@transcripts_bp.route('/mentalization-markers', methods=['GET'])
def get_mentalization_markers():
    """Récupère tous les marqueurs de mentalisation"""
    try:
        markers = MentalizationMarker.query.filter_by(is_active=True).all()
        return jsonify({
            'markers': [marker.to_dict() for marker in markers]
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur récupération marqueurs: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@transcripts_bp.route('/stats', methods=['GET'])
def get_transcript_stats():
    """Statistiques des transcriptions et analyses"""
    try:
        # Statistiques générales
        total_transcripts = Transcript.query.count()
        analyzed_transcripts = Transcript.query.filter_by(is_analyzed=True).count()
        pending_analyses = Transcript.query.filter_by(analysis_status='pending').count()
        
        # Statistiques par patient (anonymisées)
        patient_stats = db.session.query(
            Transcript.patient_id,
            db.func.count(Transcript.id).label('session_count')
        ).group_by(Transcript.patient_id).all()
        
        # Moyennes des scores de mentalisation
        mentalization_analyses = TranscriptAnalysis.query.filter_by(
            analysis_type='mentalization'
        ).all()
        
        mentalization_scores = []
        for analysis in mentalization_analyses:
            results = analysis.get_results()
            if 'mentalization_score' in results:
                mentalization_scores.append(results['mentalization_score'])
        
        avg_mentalization = sum(mentalization_scores) / len(mentalization_scores) if mentalization_scores else 0
        
        return jsonify({
            'total_transcripts': total_transcripts,
            'analyzed_transcripts': analyzed_transcripts,
            'pending_analyses': pending_analyses,
            'analysis_rate': (analyzed_transcripts / total_transcripts * 100) if total_transcripts > 0 else 0,
            'unique_patients': len(patient_stats),
            'avg_sessions_per_patient': sum([stat.session_count for stat in patient_stats]) / len(patient_stats) if patient_stats else 0,
            'avg_mentalization_score': round(avg_mentalization, 1)
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur statistiques transcriptions: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

