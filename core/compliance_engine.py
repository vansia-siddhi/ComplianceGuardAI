import re
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import logging
import time

logger = logging.getLogger(__name__)

class ComplianceEngine:
    """Main compliance scanning engine - FIXED VERSION"""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        })

    def scan(self, url):
        """Run complete compliance scan"""
        logger.info(f"Starting compliance scan for: {url}")

        scan_id = datetime.now().strftime('%Y%m%d_%H%M%S')

        results = {
            'url': url,
            'scan_id': scan_id,
            'timestamp': datetime.now().isoformat(),
            'overall_score': 0,
            'status': 'completed',
            'categories': {},
            'issues': [],
            'recommendations': [],
            'total_issues': 0,
            'high_priority': 0,
            'medium_priority': 0,
            'low_priority': 0
        }

        # Scrape website with retry
        soup = self._scrape_website(url)
        if not soup:
            results['status'] = 'failed'
            results['error'] = 'Could not scrape website. The site may be blocking requests.'
            return results

        # Run all compliance checks
        privacy_score, privacy_issues = self._check_privacy(url, soup)
        accessibility_score, accessibility_issues = self._check_accessibility(soup)
        legal_score, legal_issues = self._check_legal(url, soup)
        security_score, security_issues = self._check_security(url)

        # Ensure scores are at least 0 and at most 100
        privacy_score = max(0, min(100, privacy_score))
        accessibility_score = max(0, min(100, accessibility_score))
        legal_score = max(0, min(100, legal_score))
        security_score = max(0, min(100, security_score))

        # Calculate overall score
        overall_score = (privacy_score + accessibility_score + legal_score + security_score) / 4
        overall_score = max(0, min(100, round(overall_score, 1)))

        # Collect all issues with severity
        all_issues = []
        high_count = 0
        medium_count = 0
        low_count = 0

        for issue in privacy_issues:
            issue['category'] = 'privacy'
            all_issues.append(issue)
            if issue.get('severity') == 'high':
                high_count += 1
            elif issue.get('severity') == 'medium':
                medium_count += 1
            else:
                low_count += 1

        for issue in accessibility_issues:
            issue['category'] = 'accessibility'
            all_issues.append(issue)
            if issue.get('severity') == 'high':
                high_count += 1
            elif issue.get('severity') == 'medium':
                medium_count += 1
            else:
                low_count += 1

        for issue in legal_issues:
            issue['category'] = 'legal'
            all_issues.append(issue)
            if issue.get('severity') == 'high':
                high_count += 1
            elif issue.get('severity') == 'medium':
                medium_count += 1
            else:
                low_count += 1

        for issue in security_issues:
            issue['category'] = 'security'
            all_issues.append(issue)
            if issue.get('severity') == 'high':
                high_count += 1
            elif issue.get('severity') == 'medium':
                medium_count += 1
            else:
                low_count += 1

        results['overall_score'] = overall_score
        results['total_issues'] = len(all_issues)
        results['high_priority'] = high_count
        results['medium_priority'] = medium_count
        results['low_priority'] = low_count
        results['issues'] = all_issues

        results['categories'] = {
            'privacy': {
                'score': privacy_score,
                'issues': privacy_issues
            },
            'accessibility': {
                'score': accessibility_score,
                'issues': accessibility_issues
            },
            'legal': {
                'score': legal_score,
                'issues': legal_issues
            },
            'security': {
                'score': security_score,
                'issues': security_issues
            }
        }

        # Generate recommendations
        results['recommendations'] = self._generate_recommendations(results)

        logger.info(f"Scan completed for: {url} - Score: {overall_score}%, Issues: {len(all_issues)}")
        return results

    def _scrape_website(self, url):
        """Scrape website with retry"""
        try:
            # Try with timeout
            response = self.session.get(url, timeout=15, allow_redirects=True)

            if response.status_code == 200:
                # Check if it's HTML
                content_type = response.headers.get('content-type', '')
                if 'text/html' in content_type or 'application/xhtml' in content_type:
                    soup = BeautifulSoup(response.text, 'html.parser')
                    return soup
                else:
                    logger.warning(f"Not HTML content: {content_type}")
                    return None
            else:
                logger.warning(f"Failed to fetch {url}: Status {response.status_code}")
                return None

        except requests.exceptions.Timeout:
            logger.warning(f"Timeout fetching {url}")
            return None
        except requests.exceptions.ConnectionError:
            logger.warning(f"Connection error fetching {url}")
            return None
        except Exception as e:
            logger.error(f"Error scraping {url}: {str(e)}")
            return None

    def _check_privacy(self, url, soup):
        """Check privacy compliance"""
        issues = []
        score = 100
        text = soup.get_text().lower()

        # Check for privacy policy
        privacy_links = soup.find_all('a', href=re.compile(r'privacy|policy|data-protection', re.I))
        if not privacy_links:
            issues.append({'type': 'privacy', 'severity': 'high', 'message': 'No privacy policy link found'})
            score -= 30

        # Check for GDPR cookie consent
        cookie_notices = soup.find_all(text=re.compile(r'cookie|gdpr|data protection', re.I))
        if not cookie_notices:
            issues.append({'type': 'privacy', 'severity': 'medium', 'message': 'Cookie consent notice not found'})
            score -= 15

        # Check for data collection forms
        forms = soup.find_all('form')
        for form in forms:
            inputs = form.find_all('input')
            for input_tag in inputs:
                if input_tag.get('type') == 'email' or 'email' in input_tag.get('name', '').lower():
                    form_text = form.get_text().lower()
                    if 'privacy' not in form_text and 'data' not in form_text:
                        issues.append({'type': 'privacy', 'severity': 'medium', 'message': 'Form collects email without privacy notice'})
                        score -= 10
                        break

        return max(0, min(100, score)), issues

    def _check_accessibility(self, soup):
        """Check accessibility compliance"""
        issues = []
        score = 100

        # Check for alt text on images
        images = soup.find_all('img')
        images_without_alt = [img for img in images if not img.get('alt')]
        if images_without_alt:
            penalty = min(len(images_without_alt) * 3, 25)
            issues.append({'type': 'accessibility', 'severity': 'high', 'message': f'{len(images_without_alt)} images missing alt text'})
            score -= penalty

        # Check for heading structure
        headings = soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6'])
        if not headings:
            issues.append({'type': 'accessibility', 'severity': 'medium', 'message': 'No heading structure found'})
            score -= 15

        # Check for form labels
        forms = soup.find_all('form')
        for form in forms:
            inputs = form.find_all(['input', 'select', 'textarea'])
            for input_tag in inputs:
                if not input_tag.get('id'):
                    continue
                label = soup.find('label', {'for': input_tag.get('id')})
                if not label:
                    issues.append({'type': 'accessibility', 'severity': 'medium', 'message': 'Form element without label'})
                    score -= 5
                    break

        # Check for language attribute
        html_tag = soup.find('html')
        if html_tag and not html_tag.get('lang'):
            issues.append({'type': 'accessibility', 'severity': 'low', 'message': 'HTML language attribute missing'})
            score -= 5

        return max(0, min(100, score)), issues

    def _check_legal(self, url, soup):
        """Check legal compliance"""
        issues = []
        score = 100
        text = soup.get_text().lower()

        # Check for Terms of Service
        tos_links = soup.find_all('a', href=re.compile(r'terms|conditions|tos', re.I))
        if not tos_links:
            issues.append({'type': 'legal', 'severity': 'high', 'message': 'Terms of Service link not found'})
            score -= 30

        # Check for copyright notice
        copyright_text = soup.find_all(text=re.compile(r'copyright|©', re.I))
        if not copyright_text:
            issues.append({'type': 'legal', 'severity': 'low', 'message': 'Copyright notice not found'})
            score -= 10

        # Check for disclaimer
        disclaimer = soup.find_all(text=re.compile(r'disclaimer|liability|warranty', re.I))
        if not disclaimer:
            issues.append({'type': 'legal', 'severity': 'medium', 'message': 'Disclaimer not found'})
            score -= 15

        # Check for GDPR/CCPA compliance references
        gdpr_mentions = soup.find_all(text=re.compile(r'gdpr|ccpa|california|data protection', re.I))
        if not gdpr_mentions:
            issues.append({'type': 'legal', 'severity': 'medium', 'message': 'No GDPR/CCPA compliance references found'})
            score -= 15

        return max(0, min(100, score)), issues

    def _check_security(self, url):
        """Check security compliance"""
        issues = []
        score = 100

        try:
            # Check HTTPS
            if not url.startswith('https'):
                issues.append({'type': 'security', 'severity': 'high', 'message': 'Website not using HTTPS'})
                score -= 30

            # Check security headers
            try:
                response = self.session.get(url, timeout=10)
                headers = response.headers

                security_headers = ['X-Frame-Options', 'X-Content-Type-Options', 'X-XSS-Protection']
                missing_headers = [h for h in security_headers if h not in headers]

                if missing_headers:
                    issues.append({'type': 'security', 'severity': 'medium', 'message': f'Missing security headers: {", ".join(missing_headers)}'})
                    score -= len(missing_headers) * 10
            except:
                issues.append({'type': 'security', 'severity': 'medium', 'message': 'Could not verify security headers'})
                score -= 15

        except Exception as e:
            logger.warning(f"Security check error: {str(e)}")
            score -= 10

        return max(0, min(100, score)), issues

    def _generate_recommendations(self, results):
        """Generate recommendations based on scan results"""
        recommendations = []

        categories = results.get('categories', {})

        privacy_score = categories.get('privacy', {}).get('score', 100)
        accessibility_score = categories.get('accessibility', {}).get('score', 100)
        legal_score = categories.get('legal', {}).get('score', 100)
        security_score = categories.get('security', {}).get('score', 100)

        if privacy_score < 70:
            recommendations.append({
                'category': 'privacy',
                'priority': 'high' if privacy_score < 50 else 'medium',
                'message': 'Add a comprehensive privacy policy with GDPR/CCPA compliance'
            })
            if privacy_score < 60:
                recommendations.append({
                    'category': 'privacy',
                    'priority': 'medium',
                    'message': 'Implement cookie consent mechanism'
                })

        if accessibility_score < 70:
            recommendations.append({
                'category': 'accessibility',
                'priority': 'high' if accessibility_score < 50 else 'medium',
                'message': 'Add alt text to all images'
            })
            if accessibility_score < 60:
                recommendations.append({
                    'category': 'accessibility',
                    'priority': 'medium',
                    'message': 'Implement proper heading structure'
                })

        if legal_score < 70:
            recommendations.append({
                'category': 'legal',
                'priority': 'high' if legal_score < 50 else 'medium',
                'message': 'Add Terms of Service page'
            })
            if legal_score < 60:
                recommendations.append({
                    'category': 'legal',
                    'priority': 'medium',
                    'message': 'Add copyright notice and disclaimer'
                })

        if security_score < 70:
            recommendations.append({
                'category': 'security',
                'priority': 'high' if security_score < 50 else 'medium',
                'message': 'Implement HTTPS with valid SSL certificate'
            })
            if security_score < 60:
                recommendations.append({
                    'category': 'security',
                    'priority': 'medium',
                    'message': 'Add security headers (X-Frame-Options, X-XSS-Protection)'
                })

        return recommendations
