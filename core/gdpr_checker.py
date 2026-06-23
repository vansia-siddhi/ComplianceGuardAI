import re
import requests
from bs4 import BeautifulSoup
import logging

logger = logging.getLogger(__name__)

class GDPREngine:
    """GDPR Compliance Checker"""

    def __init__(self):
        self.gdpr_requirements = [
            {
                'id': 'lawful_basis',
                'name': 'Lawful Basis for Processing',
                'description': 'Website must specify the lawful basis for processing personal data',
                'keywords': ['lawful basis', 'legal basis', 'consent', 'contract', 'legitimate interest']
            },
            {
                'id': 'data_controller',
                'name': 'Data Controller Identification',
                'description': 'Website must identify the data controller with contact details',
                'keywords': ['data controller', 'data processor', 'responsible', 'contact']
            },
            {
                'id': 'data_subject_rights',
                'name': 'Data Subject Rights',
                'description': 'Website must inform users about their data subject rights',
                'keywords': ['right to access', 'right to erasure', 'right to rectification', 'data subject rights', 'your rights']
            },
            {
                'id': 'consent_mechanism',
                'name': 'Consent Mechanism',
                'description': 'Website must have a clear consent mechanism for data collection',
                'keywords': ['consent', 'opt-in', 'accept', 'cookie consent', 'gdpr consent']
            },
            {
                'id': 'privacy_policy',
                'name': 'Privacy Policy',
                'description': 'Website must have a comprehensive privacy policy',
                'keywords': ['privacy policy', 'privacy notice', 'data protection']
            },
            {
                'id': 'data_retention',
                'name': 'Data Retention Policy',
                'description': 'Website must specify data retention periods',
                'keywords': ['retention', 'retain', 'storage', 'keep', 'delete']
            },
            {
                'id': 'data_security',
                'name': 'Data Security Measures',
                'description': 'Website must implement appropriate data security measures',
                'keywords': ['security', 'encryption', 'protection', 'secure']
            }
        ]

    def check(self, url):
        """Check GDPR compliance of a website"""
        logger.info(f"Checking GDPR compliance for: {url}")

        results = {
            'url': url,
            'overall_status': 'pending',
            'requirements': [],
            'issues': [],
            'score': 0,
            'timestamp': datetime.now().isoformat()
        }

        try:
            # Scrape website
            headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
            response = requests.get(url, timeout=15, headers=headers, allow_redirects=True)

            if response.status_code != 200:
                results['error'] = f'Failed to fetch website (Status: {response.status_code})'
                return results

            soup = BeautifulSoup(response.text, 'html.parser')
            text = soup.get_text().lower()

            # Check each GDPR requirement
            passed = 0
            total = len(self.gdpr_requirements)

            for req in self.gdpr_requirements:
                requirement_result = {
                    'id': req['id'],
                    'name': req['name'],
                    'description': req['description'],
                    'status': 'not_found',
                    'details': [],
                    'found_in': []
                }

                # Check for keywords
                found_keywords = []
                for keyword in req['keywords']:
                    if keyword in text:
                        found_keywords.append(keyword)

                # Also check in specific elements
                for element in soup.find_all(['a', 'p', 'div', 'span', 'li']):
                    element_text = element.get_text().lower()
                    for keyword in req['keywords']:
                        if keyword in element_text and keyword not in found_keywords:
                            found_keywords.append(keyword)

                if found_keywords:
                    requirement_result['status'] = 'found'
                    requirement_result['found_in'] = found_keywords[:5]
                    passed += 1
                else:
                    requirement_result['status'] = 'missing'
                    results['issues'].append({
                        'requirement': req['name'],
                        'description': req['description'],
                        'severity': 'high' if req['id'] in ['privacy_policy', 'consent_mechanism'] else 'medium'
                    })

                results['requirements'].append(requirement_result)

            # Calculate score
            results['score'] = round((passed / total) * 100, 1)

            # Determine overall status
            if results['score'] >= 80:
                results['overall_status'] = 'compliant'
            elif results['score'] >= 60:
                results['overall_status'] = 'partially_compliant'
            else:
                results['overall_status'] = 'non_compliant'

            logger.info(f"GDPR check completed: Score={results['score']}, Status={results['overall_status']}")

        except Exception as e:
            logger.error(f"GDPR check error: {str(e)}")
            results['error'] = str(e)

        return results
