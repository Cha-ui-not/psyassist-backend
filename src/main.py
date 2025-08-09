import os
import sys
# DON'T CHANGE THIS !!!
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from flask import Flask, send_from_directory
from flask_cors import CORS
from src.models.user import db
from src.models.document import Document, ContentChunk, DocumentCategory
from src.models.study import DailyStudyPage, StudyPreferences, StudyProgress
from src.models.reports import ReportTemplate, ClinicalReport, WritingSuggestion, DeontologyCheck, ReportVersion
from src.models.transcripts import Transcript, TranscriptAnalysis, CommunicationPattern, SchemaDetection, MentalizationMarker, AnalysisReport
from src.routes.user import user_bp
from src.routes.documents import documents_bp
from src.routes.study import study_bp
from src.routes.reports import reports_bp
from src.routes.transcripts import transcripts_bp
from src.models.guides import TherapeuticTechnique, AssessmentTool, AssessmentSession, ClinicalGuide, PersonalityProfile
from src.routes.webhooks import webhooks_bp

app = Flask(__name__, static_folder=os.path.join(os.path.dirname(__file__), 'static'))
app.config['SECRET_KEY'] = 'asdf#FGSgvasgf$5$WGT'

# Configuration CORS pour permettre les requêtes cross-origin
CORS(app)

# Configuration de la base de données
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{os.path.join(os.path.dirname(__file__), 'database', 'app.db')}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Configuration pour l'upload de fichiers
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max

# Enregistrement des blueprints
app.register_blueprint(user_bp, url_prefix='/api')
app.register_blueprint(documents_bp, url_prefix='/api/documents')
app.register_blueprint(study_bp, url_prefix='/api/study')
app.register_blueprint(reports_bp, url_prefix='/api/reports')
app.register_blueprint(transcripts_bp, url_prefix='/api/transcripts')
app.register_blueprint(webhooks_bp, url_prefix='/api/webhooks')

# Initialisation de la base de données
db.init_app(app)
with app.app_context():
    db.create_all()
    
    # Création des catégories par défaut si elles n'existent pas
    if DocumentCategory.query.count() == 0:
        default_categories = [
            {'name': 'TCCCE', 'description': 'Thérapies Comportementales, Cognitives et Émotionnelles', 'color': '#3B82F6', 'icon': 'brain'},
            {'name': 'ACT', 'description': 'Acceptance and Commitment Therapy', 'color': '#10B981', 'icon': 'heart'},
            {'name': 'Thérapie des Schémas', 'description': 'Thérapie des Schémas de Young', 'color': '#8B5CF6', 'icon': 'layers'},
            {'name': 'Troubles de Personnalité', 'description': 'Évaluation et traitement des troubles de personnalité', 'color': '#F59E0B', 'icon': 'users'},
            {'name': 'Mentalisation', 'description': 'Thérapie basée sur la mentalisation', 'color': '#EF4444', 'icon': 'mind'},
            {'name': 'Déontologie', 'description': 'Code de déontologie et éthique professionnelle', 'color': '#6B7280', 'icon': 'shield'},
            {'name': 'Techniques Thérapeutiques', 'description': 'Guides pratiques et techniques spécifiques', 'color': '#EC4899', 'icon': 'tool'},
            {'name': 'Évaluation', 'description': 'Outils et questionnaires d\'évaluation', 'color': '#14B8A6', 'icon': 'clipboard'}
        ]
        
        for cat_data in default_categories:
            category = DocumentCategory(**cat_data)
            db.session.add(category)
        
        db.session.commit()
    
    # Création des préférences d'étude par défaut
    if StudyPreferences.query.count() == 0:
        default_preferences = StudyPreferences(
            user_id=1,
            preferred_topics=['TCCCE', 'Thérapie des Schémas', 'Mentalisation', 'Techniques Thérapeutiques'],
            difficulty_level='intermediate',
            study_duration=30,
            include_cases=True,
            include_techniques=True,
            include_theory=True,
            include_assessments=True,
            focus_areas=['Techniques pratiques', 'Cas cliniques', 'Évaluation de la personnalité']
        )
        default_preferences.set_preferred_topics(['TCCCE', 'Thérapie des Schémas', 'Mentalisation'])
        default_preferences.set_focus_areas(['Techniques pratiques', 'Cas cliniques'])
        
        db.session.add(default_preferences)
        db.session.commit()
    
    # Création des templates de rapports par défaut
    if ReportTemplate.query.count() == 0:
        default_templates = [
            {
                'name': 'Compte Rendu de Consultation Standard',
                'type': 'compte_rendu',
                'description': 'Template standard pour les comptes rendus de consultation en CMP',
                'template_content': {
                    'sections': [
                        {'id': 'identification', 'title': 'Identification', 'required': True, 'fields': ['patient_id', 'date_consultation']},
                        {'id': 'motif', 'title': 'Motif de consultation', 'required': True, 'fields': ['motif_principal', 'demande_patient']},
                        {'id': 'anamnese', 'title': 'Anamnèse', 'required': False, 'fields': ['histoire_trouble', 'antecedents']},
                        {'id': 'observation', 'title': 'Observation clinique', 'required': True, 'fields': ['presentation', 'comportement', 'humeur']},
                        {'id': 'evaluation', 'title': 'Évaluation', 'required': True, 'fields': ['hypotheses_diagnostiques', 'outils_utilises']},
                        {'id': 'plan', 'title': 'Plan de prise en charge', 'required': True, 'fields': ['objectifs', 'modalites', 'frequence']},
                        {'id': 'conclusion', 'title': 'Conclusion', 'required': True, 'fields': ['synthese', 'prochaine_etape']}
                    ]
                }
            },
            {
                'name': 'Note de Séance TCCCE',
                'type': 'note_seance',
                'description': 'Template pour les notes de séances en thérapie TCCCE',
                'template_content': {
                    'sections': [
                        {'id': 'info_seance', 'title': 'Informations de séance', 'required': True, 'fields': ['numero_seance', 'date', 'duree']},
                        {'id': 'objectifs', 'title': 'Objectifs de séance', 'required': True, 'fields': ['objectifs_prevus', 'objectifs_atteints']},
                        {'id': 'contenu', 'title': 'Contenu de la séance', 'required': True, 'fields': ['techniques_utilisees', 'exercices', 'discussions']},
                        {'id': 'observations', 'title': 'Observations', 'required': True, 'fields': ['reactions_patient', 'insights', 'resistances']},
                        {'id': 'devoirs', 'title': 'Devoirs et exercices', 'required': False, 'fields': ['devoirs_donnes', 'exercices_maison']},
                        {'id': 'plan_suivant', 'title': 'Plan pour la prochaine séance', 'required': True, 'fields': ['objectifs_suivants', 'techniques_prevues']}
                    ]
                }
            },
            {
                'name': 'Plan de Prise en Charge',
                'type': 'plan_prise_charge',
                'description': 'Template pour élaborer un plan de prise en charge thérapeutique',
                'template_content': {
                    'sections': [
                        {'id': 'evaluation_initiale', 'title': 'Évaluation initiale', 'required': True, 'fields': ['problematique', 'diagnostic', 'facteurs_maintien']},
                        {'id': 'objectifs', 'title': 'Objectifs thérapeutiques', 'required': True, 'fields': ['objectifs_generaux', 'objectifs_specifiques', 'criteres_reussite']},
                        {'id': 'approche', 'title': 'Approche thérapeutique', 'required': True, 'fields': ['orientation_theorique', 'techniques_principales', 'justification']},
                        {'id': 'modalites', 'title': 'Modalités', 'required': True, 'fields': ['frequence', 'duree_prevue', 'cadre_therapeutique']},
                        {'id': 'evaluation_continue', 'title': 'Évaluation continue', 'required': True, 'fields': ['outils_evaluation', 'frequence_evaluation', 'criteres_ajustement']}
                    ]
                }
            }
        ]
        
        for template_data in default_templates:
            template = ReportTemplate(**template_data)
            if template_data['name'] == 'Compte Rendu de Consultation Standard':
                template.is_default = True
            db.session.add(template)
        
        db.session.commit()
    
    # Création des suggestions d'écriture par défaut
    if WritingSuggestion.query.count() == 0:
        default_suggestions = [
            {
                'context': 'symptomes',
                'trigger_keywords': ['anxiété', 'angoisse', 'stress'],
                'suggestion_text': 'Préciser l\'intensité (échelle 0-10), la fréquence et les situations déclenchantes',
                'category': 'TCCCE',
                'priority': 5
            },
            {
                'context': 'diagnostic',
                'trigger_keywords': ['dépression', 'épisode dépressif'],
                'suggestion_text': 'Mentionner les critères DSM-5 remplis et la sévérité de l\'épisode',
                'category': 'Diagnostic',
                'priority': 5
            },
            {
                'context': 'intervention',
                'trigger_keywords': ['restructuration cognitive', 'pensées automatiques'],
                'suggestion_text': 'Décrire la technique utilisée et la réaction du patient',
                'category': 'TCCCE',
                'priority': 4
            },
            {
                'context': 'observation',
                'trigger_keywords': ['comportement', 'attitude'],
                'suggestion_text': 'Utiliser des termes objectifs et éviter les interprétations',
                'category': 'Déontologie',
                'priority': 5
            }
        ]
        
        for suggestion_data in default_suggestions:
            suggestion = WritingSuggestion(**suggestion_data)
            db.session.add(suggestion)
        
        db.session.commit()
    
    # Création des patterns de communication par défaut
    if CommunicationPattern.query.count() == 0:
        default_patterns = [
            {
                'name': 'Évitement émotionnel',
                'description': 'Tendance à éviter l\'expression ou l\'exploration des émotions',
                'category': 'emotional',
                'indicators': ['je ne sais pas', 'ça va', 'pas grave', 'je préfère ne pas en parler', 'c\'est comme ça'],
                'therapeutic_implications': 'Difficulté d\'accès aux émotions, besoin de psychoéducation émotionnelle',
                'intervention_suggestions': 'Techniques de reconnaissance émotionnelle, journal des émotions, mindfulness'
            },
            {
                'name': 'Pensées catastrophiques',
                'description': 'Tendance à imaginer le pire scénario possible',
                'category': 'cognitive',
                'indicators': ['le pire', 'catastrophe', 'terrible', 'affreux', 'dramatique', 'c\'est fini'],
                'therapeutic_implications': 'Biais cognitif de catastrophisation, anxiété anticipatoire',
                'intervention_suggestions': 'Restructuration cognitive, technique de la flèche descendante, probabilités réalistes'
            },
            {
                'name': 'Perfectionnisme',
                'description': 'Standards irréalistes et peur de l\'échec',
                'category': 'cognitive',
                'indicators': ['parfait', 'impeccable', 'sans faute', 'tout ou rien', 'échec total', 'pas assez bien'],
                'therapeutic_implications': 'Risque de procrastination, anxiété de performance, estime de soi fragile',
                'intervention_suggestions': 'Assouplissement des standards, acceptation de l\'imperfection, auto-compassion'
            },
            {
                'name': 'Ruminations',
                'description': 'Pensées répétitives et difficiles à contrôler',
                'category': 'cognitive',
                'indicators': ['je repense sans arrêt', 'ça tourne en boucle', 'je n\'arrive pas à m\'empêcher', 'encore et encore'],
                'therapeutic_implications': 'Maintien de l\'humeur dépressive, difficultés de concentration',
                'intervention_suggestions': 'Techniques de défusion cognitive, mindfulness, activités d\'engagement'
            },
            {
                'name': 'Isolement social',
                'description': 'Retrait des relations sociales et évitement des autres',
                'category': 'behavioral',
                'indicators': ['seul', 'personne ne comprend', 'je m\'isole', 'éviter les gens', 'rester chez moi'],
                'therapeutic_implications': 'Maintien de la dépression, perte de soutien social',
                'intervention_suggestions': 'Exposition graduelle, compétences sociales, activation comportementale'
            }
        ]
        
        for pattern_data in default_patterns:
            pattern = CommunicationPattern(**pattern_data)
            db.session.add(pattern)
        
        db.session.commit()
    
    # Création des schémas de détection par défaut
    if SchemaDetection.query.count() == 0:
        default_schemas = [
            {
                'schema_name': 'Abandon/Instabilité',
                'schema_domain': 'Séparation et Rejet',
                'description': 'Croyance que les personnes significatives ne pourront pas continuer à apporter leur soutien',
                'verbal_indicators': ['ils vont me quitter', 'personne ne reste', 'je finis toujours seul', 'on m\'abandonne'],
                'emotional_indicators': ['peur de l\'abandon', 'anxiété de séparation', 'tristesse anticipatoire'],
                'behavioral_indicators': ['évitement des relations', 'attachement excessif', 'tests de la relation'],
                'intervention_strategies': ['thérapie des schémas', 'travail sur l\'attachement', 'reparentage limité']
            },
            {
                'schema_name': 'Méfiance/Abus',
                'schema_domain': 'Séparation et Rejet',
                'description': 'Attente que les autres vont faire du mal, abuser, humilier ou tromper',
                'verbal_indicators': ['on ne peut faire confiance à personne', 'ils vont me faire du mal', 'méfiance'],
                'emotional_indicators': ['colère', 'méfiance', 'vigilance excessive'],
                'behavioral_indicators': ['évitement des relations intimes', 'hypervigilance', 'agressivité défensive'],
                'intervention_strategies': ['travail sur la confiance', 'exposition graduelle', 'restructuration cognitive']
            },
            {
                'schema_name': 'Carence Affective',
                'schema_domain': 'Séparation et Rejet',
                'description': 'Croyance que ses besoins émotionnels ne seront jamais satisfaits de manière adéquate',
                'verbal_indicators': ['personne ne me comprend', 'je ne compte pour personne', 'manque d\'affection'],
                'emotional_indicators': ['vide émotionnel', 'solitude', 'tristesse chronique'],
                'behavioral_indicators': ['recherche excessive d\'attention', 'relations superficielles multiples'],
                'intervention_strategies': ['reparentage limité', 'travail sur l\'auto-compassion', 'thérapie de groupe']
            },
            {
                'schema_name': 'Imperfection/Honte',
                'schema_domain': 'Séparation et Rejet',
                'description': 'Sentiment d\'être défaillant, mauvais, non désiré ou inférieur',
                'verbal_indicators': ['je suis nul', 'je ne vaux rien', 'je suis défaillant', 'honte de moi'],
                'emotional_indicators': ['honte', 'culpabilité', 'sentiment d\'infériorité'],
                'behavioral_indicators': ['évitement social', 'perfectionnisme compensatoire', 'auto-sabotage'],
                'intervention_strategies': ['travail sur l\'estime de soi', 'auto-compassion', 'restructuration cognitive']
            },
            {
                'schema_name': 'Dépendance/Incompétence',
                'schema_domain': 'Manque d\'Autonomie',
                'description': 'Croyance en son incapacité à gérer ses responsabilités quotidiennes de manière compétente',
                'verbal_indicators': ['je n\'y arrive pas', 'je ne sais pas faire', 'j\'ai besoin d\'aide', 'incompétent'],
                'emotional_indicators': ['anxiété', 'sentiment d\'impuissance', 'peur de l\'échec'],
                'behavioral_indicators': ['évitement des responsabilités', 'dépendance excessive', 'procrastination'],
                'intervention_strategies': ['développement de l\'autonomie', 'exposition graduelle', 'renforcement des compétences']
            }
        ]
        
        for schema_data in default_schemas:
            schema = SchemaDetection(**schema_data)
            db.session.add(schema)
        
        db.session.commit()
    
    # Création des marqueurs de mentalisation par défaut
    if MentalizationMarker.query.count() == 0:
        default_markers = [
            {
                'marker_type': 'positive',
                'marker_name': 'Reconnaissance des états mentaux',
                'description': 'Capacité à identifier et nommer ses propres états mentaux',
                'linguistic_patterns': ['je ressens', 'j\'ai l\'impression', 'je pense que', 'il me semble'],
                'examples': ['Je ressens de la colère quand...', 'J\'ai l\'impression d\'être triste'],
                'scoring_weight': 2.0
            },
            {
                'marker_type': 'positive',
                'marker_name': 'Perspective taking',
                'description': 'Capacité à comprendre le point de vue d\'autrui',
                'linguistic_patterns': ['il/elle doit penser', 'de son point de vue', 'il/elle ressent', 'à sa place'],
                'examples': ['De son point de vue, c\'était logique', 'Elle devait se sentir blessée'],
                'scoring_weight': 2.5
            },
            {
                'marker_type': 'positive',
                'marker_name': 'Nuances émotionnelles',
                'description': 'Capacité à exprimer des émotions complexes et nuancées',
                'linguistic_patterns': ['à la fois.*et', 'mélange de', 'ambivalent', 'contradictoire'],
                'examples': ['Je ressens à la fois de la joie et de la tristesse', 'C\'est un mélange de colère et de déception'],
                'scoring_weight': 3.0
            },
            {
                'marker_type': 'negative',
                'marker_name': 'Pensée concrète',
                'description': 'Difficulté à accéder aux états mentaux, pensée factuelle',
                'linguistic_patterns': ['c\'est comme ça', 'les faits sont', 'objectivement', 'concrètement'],
                'examples': ['C\'est comme ça, point final', 'Les faits parlent d\'eux-mêmes'],
                'scoring_weight': -1.5
            },
            {
                'marker_type': 'negative',
                'marker_name': 'Alexithymie',
                'description': 'Difficulté à identifier et exprimer les émotions',
                'linguistic_patterns': ['je ne sais pas ce que je ressens', 'aucune idée', 'pas d\'émotion', 'rien'],
                'examples': ['Je ne sais pas ce que je ressens', 'Je ne ressens rien du tout'],
                'scoring_weight': -2.0
            },
            {
                'marker_type': 'negative',
                'marker_name': 'Projection excessive',
                'description': 'Attribution systématique de ses propres états mentaux aux autres',
                'linguistic_patterns': ['tout le monde pense', 'évidemment que', 'forcément', 'c\'est sûr que'],
                'examples': ['Tout le monde pense comme moi', 'C\'est sûr qu\'il est en colère'],
                'scoring_weight': -1.0
            }
        ]
        
        for marker_data in default_markers:
            marker = MentalizationMarker(**marker_data)
            db.session.add(marker)
        
        db.session.commit()
    
    # Création des règles de déontologie par défaut
    if DeontologyCheck.query.count() == 0:
        default_rules = [
            {
                'rule_name': 'Éviter les termes stigmatisants',
                'check_pattern': r'\b(fou|folle|cinglé|taré|malade mental)\b',
                'rule_description': 'Éviter l\'utilisation de termes stigmatisants ou péjoratifs',
                'severity': 'error',
                'suggestion': 'Utiliser des termes cliniques appropriés'
            },
            {
                'rule_name': 'Confidentialité des informations',
                'check_pattern': r'\b(nom|prénom|adresse|téléphone)\b',
                'rule_description': 'Vérifier que les informations identifiantes sont anonymisées',
                'severity': 'warning',
                'suggestion': 'Remplacer par des identifiants anonymes'
            },
            {
                'rule_name': 'Objectivité des observations',
                'check_pattern': r'\b(je pense|j\'ai l\'impression|il me semble)\b',
                'rule_description': 'Maintenir l\'objectivité dans les observations cliniques',
                'severity': 'info',
                'suggestion': 'Reformuler de manière objective'
            }
        ]
        
        for rule_data in default_rules:
            rule = DeontologyCheck(**rule_data)
            db.session.add(rule)
        
        db.session.commit()

@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve(path):
    static_folder_path = app.static_folder
    if static_folder_path is None:
            return "Static folder not configured", 404

    if path != "" and os.path.exists(os.path.join(static_folder_path, path)):
        return send_from_directory(static_folder_path, path)
    else:
        index_path = os.path.join(static_folder_path, 'index.html')
        if os.path.exists(index_path):
            return send_from_directory(static_folder_path, 'index.html')
        else:
            return "index.html not found", 404

@app.route('/api/health', methods=['GET'])
def health_check():
    """Point de contrôle de santé de l'API"""
    return {'status': 'healthy', 'message': 'PsyAssist API is running'}

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
