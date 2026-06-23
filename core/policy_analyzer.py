import re
import requests
from bs4 import BeautifulSoup
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class PolicyAnalyzer:
    """Privacy Policy Analyzer"""

    def __init__(self):
        self.policy_sections = [
            {
                'id': 'data_collection',
                'name': 'Data Collection',
                'keywords': ['collect', 'gather', 'obtain', 'information you provide', 'personal data']
            },
            {
                'id': 'data_usage',
                'name': 'Data Usage',
                'keywords': ['use', 'process', 'store', 'handle', 'utilize']
            },
            {
                'id': 'data_sharing',
                'name': 'Data Sharing',
                'keywords': ['share', 'third party', 'disclose', 'transfer', 'partners']
            },
            {
                'id': 'user_rights',
                'name': 'User Rights',
                'keywords': ['right', 'access', 'delete', 'rectify', 'portability', 'object']
            },
            {
                'id': 'cookies',
                'name': 'Cookies',
                'keywords': ['cookie', 'tracking', 'beacon', 'analytics', 'web storage']
            },
            {
                'id': 'security',
                'name': 'Security',
                'keywords': ['security', 'encrypt', 'protect', 'safeguard', 'breach']
            },
            {
                'id': 'retention',
                'name': 'Data Retention',
                'keywords': ['retain', 'retention', 'keep', 'storage', 'delete']
            },
            {
                'id': 'children',
                'name': 'Children\'s Privacy',
                'keywords': ['children', 'minor', 'under 13', 'COPPA', 'parental']
            },
            {
                'id': 'international',
                'name': 'International Data Transfer',
                'keywords': ['international', 'cross-border', 'transfer', 'EU', 'GDPR']
            },
            {
                'id': 'changes',
                'name': 'Policy Changes',
                'keywords': ['change', 'update', 'modify', 'revise', 'version']
            }
        ]

    def analyze(self, url):
        """Analyze privacy policy of a website"""
        logger.info(f"Analyzing policy for: {url}")

        results = {
            'url': url,
            'policy_found': False,
            'policy_url': None,
            'sections': [],
            'compliance_score': 0,
            'issues': [],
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

            # Find privacy policy link
            policy_links = []
            for link in soup.find_all('a', href=True):
                href = link.get('href', '').lower()
                text = link.get_text().lower()
                if 'privacy' in href or 'privacy' in text or 'data-protection' in href:
                    policy_links.append({
                        'text': link.get_text().strip(),
                        'url': href if href.startswith('http') else url + href
                    })

            if policy_links:
                results['policy_found'] = True
                results['policy_url'] = policy_links[0]['url']

                # Fetch and analyze policy
                policy_response = requests.get(policy_links[0]['url'], timeout=15, headers=headers)
                if policy_response.status_code == 200:
                    policy_text = policy_response.text
                    policy_soup = BeautifulSoup(policy_text, 'html.parser')
                    policy_text_lower = policy_soup.get_text().lower()

                    total_sections = len(self.policy_sections)
                    found_sections = 0

                    for section in self.policy_sections:
                        section_result = {
                            'id': section['id'],
                            'name': section['name'],
                            'status': 'not_found',
                            'keywords_found': []
                        }

                        found_keywords = []
                        for keyword in section['keywords']:
                            if keyword in policy_text_lower:
                                found_keywords.append(keyword)

                        if found_keywords:
                            section_result['status'] = 'found'
                            section_result['keywords_found'] = found_keywords
                            found_sections += 1
                        else:
                            results['issues'].append({
                                'section': section['name'],
                                'description': f'No information found about {section["name"].lower()}'
                            })

                        results['sections'].append(section_result)

                    results['compliance_score'] = round((found_sections / total_sections) * 100, 1)

            else:
                results['issues'].append({
                    'section': 'General',
                    'description': 'No privacy policy found on the website'
                })

            logger.info(f"Policy analysis completed: Score={results['compliance_score']}")

        except Exception as e:
            logger.error(f"Policy analysis error: {str(e)}")
            results['error'] = str(e)

        return results
