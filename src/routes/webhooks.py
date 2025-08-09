from flask import Blueprint, request, jsonify, current_app
import hmac
import hashlib
import json
import requests
from datetime import datetime

from src.models.user import db

webhooks_bp = Blueprint('webhooks', __name__)

# Configuration des webhooks
WEBHOOK_CONFIGS = {}

def verify_webhook_signature(payload, signature, secret):
    """Vérifie la signature HMAC du webhook"""
    if not signature or not secret:
        return False
    
    expected = hmac.new(
        secret.encode(),
        payload.encode(),
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(f"sha256={expected}", signature)

def send_webhook(event_type, data, webhook_url=None, secret=None):
    """Envoie un webhook à Make ou autre service"""
    try:
        if not webhook_url:
            # Récupérer l'URL configurée pour ce type d'événement
            webhook_url = WEBHOOK_CONFIGS.get(event_type, {}).get('url')
            secret = WEBHOOK_CONFIGS.get(event_type, {}).get('secret')
        
        if not webhook_url:
            return False
        
        payload = {
            'event': event_type,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'data': data
        }
        
        payload_json = json.dumps(payload)
        
        headers = {
            'Content-Type': 'application/json',
            'User-Agent': 'PsyAssist-Webhook/1.0'
        }
        
        # Ajouter signature si secret fourni
        if secret:
            signature = hmac.new(
                secret.encode(),
                payload_json.encode(),
                hashlib.sha256
            ).hexdigest()
            headers['X-PsyAssist-Signature'] = f"sha256={signature}"
        
        response = requests.post(
            webhook_url,
            data=payload_json,
            headers=headers,
            timeout=10
        )
        
        return response.status_code == 200
        
    except Exception as e:
        current_app.logger.error(f"Erreur envoi webhook: {str(e)}")
        return False

@webhooks_bp.route('/configure', methods=['POST'])
def configure_webhook():
    """Configure un webhook pour un type d'événement"""
    try:
        data = request.get_json()
        
        event_type = data.get('event_type')
        webhook_url = data.get('url')
        secret = data.get('secret')
        
        if not event_type or not webhook_url:
            return jsonify({'error': 'event_type et url requis'}), 400
        
        WEBHOOK_CONFIGS[event_type] = {
            'url': webhook_url,
            'secret': secret,
            'created_at': datetime.utcnow().isoformat()
        }
        
        return jsonify({
            'message': 'Webhook configuré avec succès',
            'event_type': event_type,
            'url': webhook_url
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur configuration webhook: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@webhooks_bp.route('/test', methods=['POST'])
def test_webhook():
    """Teste un webhook avec des données factices"""
    try:
        data = request.get_json()
        event_type = data.get('event_type', 'test')
        
        test_data = {
            'test': True,
            'message': 'Ceci est un test de webhook',
            'timestamp': datetime.utcnow().isoformat()
        }
        
        success = send_webhook(event_type, test_data)
        
        return jsonify({
            'success': success,
            'message': 'Test webhook envoyé' if success else 'Échec envoi webhook'
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur test webhook: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@webhooks_bp.route('/patient/create', methods=['POST'])
def webhook_patient_create():
    """Webhook entrant pour créer un patient depuis Make"""
    try:
        # Vérifier la signature si configurée
        signature = request.headers.get('X-Make-Signature')
        if signature:
            payload = request.get_data(as_text=True)
            secret = current_app.config.get('WEBHOOK_SECRET')
            if not verify_webhook_signature(payload, signature, secret):
                return jsonify({'error': 'Signature invalide'}), 401
        
        data = request.get_json()
        patient_id = data.get('patient_id')
        source = data.get('source', 'webhook')
        metadata = data.get('metadata', {})
        
        if not patient_id:
            return jsonify({'error': 'patient_id requis'}), 400
        
        # Ici vous pourriez créer le patient dans votre système
        # Pour l'instant, on simule juste la création
        
        # Envoyer webhook de confirmation
        send_webhook('patient_created', {
            'patient_id': patient_id,
            'source': source,
            'metadata': metadata
        })
        
        return jsonify({
            'message': 'Patient créé avec succès',
            'patient_id': patient_id
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur création patient webhook: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@webhooks_bp.route('/session/update', methods=['POST'])
def webhook_session_update():
    """Webhook entrant pour mettre à jour une séance depuis Make"""
    try:
        data = request.get_json()
        session_id = data.get('session_id')
        status = data.get('status')
        notes = data.get('notes')
        
        if not session_id:
            return jsonify({'error': 'session_id requis'}), 400
        
        # Ici vous pourriez mettre à jour la séance dans votre système
        
        # Envoyer webhook de confirmation
        send_webhook('session_updated', {
            'session_id': session_id,
            'status': status,
            'notes': notes
        })
        
        return jsonify({
            'message': 'Séance mise à jour avec succès',
            'session_id': session_id
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur mise à jour séance webhook: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@webhooks_bp.route('/calendar/sync', methods=['POST'])
def webhook_calendar_sync():
    """Webhook pour synchroniser avec le calendrier"""
    try:
        data = request.get_json()
        event_type = data.get('event_type')  # 'created', 'updated', 'deleted'
        event_data = data.get('event_data', {})
        
        if event_type == 'created':
            # Nouveau RDV créé
            send_webhook('appointment_scheduled', {
                'patient_id': event_data.get('patient_id'),
                'appointment_date': event_data.get('start_time'),
                'duration': event_data.get('duration', 60),
                'type': event_data.get('type', 'consultation')
            })
            
        elif event_type == 'updated':
            # RDV modifié
            send_webhook('appointment_updated', event_data)
            
        elif event_type == 'deleted':
            # RDV annulé
            send_webhook('appointment_cancelled', event_data)
        
        return jsonify({'message': 'Synchronisation calendrier réussie'})
        
    except Exception as e:
        current_app.logger.error(f"Erreur sync calendrier: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@webhooks_bp.route('/make/document-created', methods=['POST'])
def make_document_created():
    """Webhook spécifique pour Make quand un document est créé"""
    try:
        data = request.get_json()
        
        # Données formatées pour Make
        make_data = {
            'document_id': data.get('document_id'),
            'document_type': data.get('type'),
            'patient_id': data.get('patient_id'),
            'title': data.get('title'),
            'status': data.get('status'),
            'created_at': data.get('created_at'),
            'download_url': f"/api/reports/{data.get('document_id')}/export?format=pdf"
        }
        
        # Envoyer à Make
        make_webhook_url = current_app.config.get('MAKE_WEBHOOK_URL')
        if make_webhook_url:
            success = send_webhook('document_created', make_data, make_webhook_url)
            
            return jsonify({
                'success': success,
                'message': 'Document envoyé à Make' if success else 'Échec envoi à Make'
            })
        
        return jsonify({'message': 'Aucun webhook Make configuré'})
        
    except Exception as e:
        current_app.logger.error(f"Erreur webhook Make: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@webhooks_bp.route('/make/analysis-completed', methods=['POST'])
def make_analysis_completed():
    """Webhook spécifique pour Make quand une analyse est terminée"""
    try:
        data = request.get_json()
        
        # Données formatées pour Make
        make_data = {
            'transcript_id': data.get('transcript_id'),
            'patient_id': data.get('patient_id'),
            'analysis_types': data.get('analysis_types', []),
            'key_findings': data.get('key_findings', []),
            'mentalization_score': data.get('mentalization_score'),
            'confidence_level': data.get('confidence_level'),
            'report_url': f"/api/transcripts/{data.get('transcript_id')}/report"
        }
        
        # Envoyer à Make
        make_webhook_url = current_app.config.get('MAKE_ANALYSIS_WEBHOOK_URL')
        if make_webhook_url:
            success = send_webhook('analysis_completed', make_data, make_webhook_url)
            
            return jsonify({
                'success': success,
                'message': 'Analyse envoyée à Make' if success else 'Échec envoi à Make'
            })
        
        return jsonify({'message': 'Aucun webhook Make configuré'})
        
    except Exception as e:
        current_app.logger.error(f"Erreur webhook analyse Make: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@webhooks_bp.route('/status', methods=['GET'])
def webhook_status():
    """Statut des webhooks configurés"""
    try:
        return jsonify({
            'configured_webhooks': list(WEBHOOK_CONFIGS.keys()),
            'webhook_configs': {
                event: {
                    'url': config['url'],
                    'has_secret': bool(config.get('secret')),
                    'created_at': config['created_at']
                }
                for event, config in WEBHOOK_CONFIGS.items()
            }
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur statut webhooks: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

@webhooks_bp.route('/logs', methods=['GET'])
def webhook_logs():
    """Logs des webhooks (simulation)"""
    try:
        # Dans une vraie implémentation, vous récupéreriez les logs depuis une base de données
        sample_logs = [
            {
                'timestamp': '2024-01-15T10:30:00Z',
                'event': 'document_created',
                'status': 'success',
                'webhook_url': 'https://hook.make.com/xxx',
                'response_code': 200
            },
            {
                'timestamp': '2024-01-15T10:25:00Z',
                'event': 'analysis_completed',
                'status': 'failed',
                'webhook_url': 'https://hook.make.com/yyy',
                'response_code': 500,
                'error': 'Timeout'
            }
        ]
        
        return jsonify({
            'logs': sample_logs,
            'total': len(sample_logs)
        })
        
    except Exception as e:
        current_app.logger.error(f"Erreur logs webhooks: {str(e)}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500

