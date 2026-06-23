import os
import json
import logging
from datetime import datetime
from flask import Flask, request, jsonify, render_template, send_file
from flask_cors import CORS
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__, static_folder='static', template_folder='templates')
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')
CORS(app)

# Create necessary directories
os.makedirs('reports', exist_ok=True)
os.makedirs('data', exist_ok=True)
os.makedirs('logs', exist_ok=True)

# Import core modules
from core.compliance_engine import ComplianceEngine
from core.gdpr_checker import GDPREngine
from core.wcag_checker import WCAGEngine
from core.policy_analyzer import PolicyAnalyzer
from core.report_generator import ReportGenerator

# Initialize engines
compliance_engine = ComplianceEngine()
gdpr_engine = GDPREngine()
wcag_engine = WCAGEngine()
policy_analyzer = PolicyAnalyzer()
report_generator = ReportGenerator()

# ============================================
# Routes
# ============================================

@app.route('/')
def index():
    """Main dashboard page"""
    return render_template('index.html')

@app.route('/dashboard')
def dashboard():
    """Dashboard page"""
    return render_template('dashboard.html')

@app.route('/compliance')
def compliance():
    """Compliance check page"""
    return render_template('compliance.html')

@app.route('/report/<report_id>')
def view_report(report_id):
    """View a specific report"""
    return render_template('report.html', report_id=report_id)

@app.route('/api/scan', methods=['POST'])
def scan_website():
    """Scan a website for compliance issues"""
    try:
        data = request.get_json()
        url = data.get('url', '').strip()

        if not url:
            return jsonify({'error': 'URL is required'}), 400

        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url

        logger.info(f"Starting compliance scan for: {url}")

        # Run compliance scan
        results = compliance_engine.scan(url)

        # Ensure we have a scan_id
        if not results.get('scan_id'):
            results['scan_id'] = datetime.now().strftime('%Y%m%d_%H%M%S')

        # Generate report
        report = report_generator.generate_scan_report(results)

        # Save report with scan_id as filename
        report_id = results.get('scan_id')
        report_path = f'reports/report_{report_id}.json'
        with open(report_path, 'w') as f:
            json.dump(results, f, indent=2)

        return jsonify({
            'success': True,
            'report_id': report_id,
            'results': results,
            'report': report
        })

    except Exception as e:
        logger.error(f"Scan error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/gdpr', methods=['POST'])
def check_gdpr():
    """Check GDPR compliance"""
    try:
        data = request.get_json()
        url = data.get('url', '').strip()

        if not url:
            return jsonify({'error': 'URL is required'}), 400

        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url

        logger.info(f"Starting GDPR check for: {url}")

        results = gdpr_engine.check(url)

        return jsonify({
            'success': True,
            'results': results
        })

    except Exception as e:
        logger.error(f"GDPR check error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/wcag', methods=['POST'])
def check_wcag():
    """Check WCAG accessibility compliance"""
    try:
        data = request.get_json()
        url = data.get('url', '').strip()

        if not url:
            return jsonify({'error': 'URL is required'}), 400

        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url

        logger.info(f"Starting WCAG check for: {url}")

        results = wcag_engine.check(url)

        return jsonify({
            'success': True,
            'results': results
        })

    except Exception as e:
        logger.error(f"WCAG check error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/policy', methods=['POST'])
def analyze_policy():
    """Analyze privacy policy"""
    try:
        data = request.get_json()
        url = data.get('url', '').strip()

        if not url:
            return jsonify({'error': 'URL is required'}), 400

        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url

        logger.info(f"Analyzing policy for: {url}")

        results = policy_analyzer.analyze(url)

        return jsonify({
            'success': True,
            'results': results
        })

    except Exception as e:
        logger.error(f"Policy analysis error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/report/<report_id>', methods=['GET'])
def get_report(report_id):
    """Get a saved report"""
    try:
        # Try with report_ prefix
        report_path = f'reports/report_{report_id}.json'
        if not os.path.exists(report_path):
            # Try without prefix
            report_path = f'reports/{report_id}.json'
            if not os.path.exists(report_path):
                return jsonify({'error': 'Report not found'}), 404

        with open(report_path, 'r') as f:
            report_data = json.load(f)

        return jsonify(report_data)

    except Exception as e:
        logger.error(f"Report fetch error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/reports', methods=['GET'])
def list_reports():
    """List all reports"""
    try:
        reports = []
        for filename in os.listdir('reports'):
            if filename.endswith('.json'):
                filepath = os.path.join('reports', filename)
                try:
                    with open(filepath, 'r') as f:
                        data = json.load(f)
                        # Extract report ID from filename
                        report_id = filename.replace('report_', '').replace('.json', '')
                        reports.append({
                            'id': report_id,
                            'url': data.get('url', ''),
                            'timestamp': data.get('timestamp', ''),
                            'score': data.get('overall_score', 0)
                        })
                except:
                    continue

        # Sort by timestamp (newest first)
        reports.sort(key=lambda x: x.get('timestamp', ''), reverse=True)

        return jsonify({'reports': reports})

    except Exception as e:
        logger.error(f"Reports list error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/export-pdf/<report_id>', methods=['GET'])
def export_pdf(report_id):
    """Export report as PDF"""
    try:
        # Try with report_ prefix
        report_path = f'reports/report_{report_id}.json'
        if not os.path.exists(report_path):
            # Try without prefix
            report_path = f'reports/{report_id}.json'
            if not os.path.exists(report_path):
                return jsonify({'error': 'Report not found'}), 404

        with open(report_path, 'r') as f:
            report_data = json.load(f)

        pdf_path = f'reports/report_{report_id}.pdf'

        # Generate PDF
        report_generator.export_pdf(report_data, pdf_path)

        if os.path.exists(pdf_path):
            return send_file(pdf_path, as_attachment=True, download_name=f'compliance_report_{report_id}.pdf')
        else:
            return jsonify({'error': 'PDF generation failed'}), 500

    except Exception as e:
        logger.error(f"PDF export error: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0'
    })

# ============================================
# Main
# ============================================

if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    debug = os.getenv('DEBUG', 'True').lower() == 'true'

    print(f"""
    ========================================
    ComplianceGuard AI
    ========================================
    Running on: http://localhost:{port}
    Version: 1.0.0
    Status: Ready
    ========================================
    """)

    app.run(debug=debug, host='0.0.0.0', port=port)


    # In the /api/scan route, after getting results:

# Ensure we have all fields
if 'total_issues' not in results:
    results['total_issues'] = len(results.get('issues', []))
if 'high_priority' not in results:
    results['high_priority'] = sum(1 for i in results.get('issues', []) if i.get('severity') == 'high')
if 'medium_priority' not in results:
    results['medium_priority'] = sum(1 for i in results.get('issues', []) if i.get('severity') == 'medium')
if 'low_priority' not in results:
    results['low_priority'] = sum(1 for i in results.get('issues', []) if i.get('severity') == 'low')

# Also add to the report
report['total_issues'] = results['total_issues']
report['high_priority'] = results['high_priority']
report['medium_priority'] = results['medium_priority']
report['low_priority'] = results['low_priority']
