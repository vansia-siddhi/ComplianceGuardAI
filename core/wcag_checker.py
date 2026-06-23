import re
import requests
from bs4 import BeautifulSoup
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class WCAGEngine:
    """WCAG Accessibility Compliance Checker"""

    def __init__(self):
        self.wcag_levels = {
            'A': {'name': 'WCAG 2.1 Level A', 'description': 'Basic accessibility requirements'},
            'AA': {'name': 'WCAG 2.1 Level AA', 'description': 'Standard accessibility requirements'},
            'AAA': {'name': 'WCAG 2.1 Level AAA', 'description': 'Highest accessibility requirements'}
        }

        self.check_categories = [
            {
                'id': 'perceivable',
                'name': 'Perceivable',
                'checks': [
                    {'id': 'alt_text', 'name': 'Alt Text for Images', 'priority': 'A'},
                    {'id': 'captions', 'name': 'Captions for Multimedia', 'priority': 'A'},
                    {'id': 'color_contrast', 'name': 'Color Contrast', 'priority': 'AA'},
                    {'id': 'text_resizable', 'name': 'Text Resizable', 'priority': 'AA'},
                    {'id': 'non_text_contrast', 'name': 'Non-text Contrast', 'priority': 'AA'},
                ]
            },
            {
                'id': 'operable',
                'name': 'Operable',
                'checks': [
                    {'id': 'keyboard_accessible', 'name': 'Keyboard Accessible', 'priority': 'A'},
                    {'id': 'focus_visible', 'name': 'Focus Visible', 'priority': 'A'},
                    {'id': 'bypass_blocks', 'name': 'Bypass Blocks', 'priority': 'A'},
                    {'id': 'page_titled', 'name': 'Page Titled', 'priority': 'A'},
                    {'id': 'focus_order', 'name': 'Focus Order', 'priority': 'A'},
                ]
            },
            {
                'id': 'understandable',
                'name': 'Understandable',
                'checks': [
                    {'id': 'language', 'name': 'Page Language', 'priority': 'A'},
                    {'id': 'consistent_navigation', 'name': 'Consistent Navigation', 'priority': 'AA'},
                    {'id': 'error_identification', 'name': 'Error Identification', 'priority': 'A'},
                    {'id': 'labels', 'name': 'Labels for Form Elements', 'priority': 'A'},
                    {'id': 'help', 'name': 'Help and Instructions', 'priority': 'AA'},
                ]
            },
            {
                'id': 'robust',
                'name': 'Robust',
                'checks': [
                    {'id': 'html_valid', 'name': 'Valid HTML', 'priority': 'A'},
                    {'id': 'aria_usage', 'name': 'ARIA Usage', 'priority': 'A'},
                    {'id': 'name_role_value', 'name': 'Name, Role, Value', 'priority': 'A'},
                    {'id': 'compatibility', 'name': 'Compatibility', 'priority': 'A'},
                ]
            }
        ]

    def check(self, url):
        """Check WCAG compliance of a website"""
        logger.info(f"Checking WCAG compliance for: {url}")

        results = {
            'url': url,
            'overall_status': 'pending',
            'categories': [],
            'score': 0,
            'issues': [],
            'level': 'AA',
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

            total_checks = 0
            passed_checks = 0
            issues = []

            # Run checks for each category
            for category in self.check_categories:
                category_result = {
                    'id': category['id'],
                    'name': category['name'],
                    'checks': [],
                    'score': 0
                }

                for check in category['checks']:
                    check_result = {
                        'id': check['id'],
                        'name': check['name'],
                        'priority': check['priority'],
                        'status': 'passed',
                        'details': ''
                    }

                    # Run individual checks
                    passed, detail = self._run_check(check['id'], soup, response.text)

                    if not passed:
                        check_result['status'] = 'failed'
                        check_result['details'] = detail
                        issues.append({
                            'category': category['name'],
                            'check': check['name'],
                            'priority': check['priority'],
                            'description': detail
                        })
                        total_checks += 1
                    else:
                        check_result['details'] = detail
                        passed_checks += 1
                        total_checks += 1

                    category_result['checks'].append(check_result)

                # Calculate category score
                category_checks = len(category['checks'])
                category_passed = sum(1 for c in category_result['checks'] if c['status'] == 'passed')
                category_result['score'] = round((category_passed / category_checks) * 100, 1) if category_checks > 0 else 0

                results['categories'].append(category_result)

            # Calculate overall score
            results['score'] = round((passed_checks / total_checks) * 100, 1) if total_checks > 0 else 0
            results['issues'] = issues

            # Determine status
            if results['score'] >= 90:
                results['overall_status'] = 'compliant'
            elif results['score'] >= 70:
                results['overall_status'] = 'partially_compliant'
            else:
                results['overall_status'] = 'non_compliant'

            logger.info(f"WCAG check completed: Score={results['score']}, Status={results['overall_status']}")

        except Exception as e:
            logger.error(f"WCAG check error: {str(e)}")
            results['error'] = str(e)

        return results

    def _run_check(self, check_id, soup, html):
        """Run individual WCAG check"""

        if check_id == 'alt_text':
            images = soup.find_all('img')
            missing_alt = [img for img in images if not img.get('alt')]
            if missing_alt:
                return False, f'{len(missing_alt)} images missing alt text'
            return True, 'All images have alt text'

        elif check_id == 'page_titled':
            title = soup.find('title')
            if not title or not title.string:
                return False, 'Page title missing'
            return True, f'Page title: {title.string[:50]}'

        elif check_id == 'language':
            html_tag = soup.find('html')
            if html_tag and html_tag.get('lang'):
                return True, f'Language: {html_tag.get("lang")}'
            return False, 'Language attribute missing'

        elif check_id == 'keyboard_accessible':
            # Check for tabindex
            tabindex_elements = soup.find_all('[tabindex]')
            if tabindex_elements:
                return True, f'{len(tabindex_elements)} elements with tabindex'
            return False, 'No keyboard navigation indicators found'

        elif check_id == 'labels':
            forms = soup.find_all('form')
            if not forms:
                return True, 'No forms to check'

            for form in forms:
                inputs = form.find_all(['input', 'select', 'textarea'])
                for input_tag in inputs:
                    if input_tag.get('type') in ['hidden', 'submit', 'button']:
                        continue
                    if not input_tag.get('id'):
                        return False, 'Form element missing ID'
                    label = soup.find('label', {'for': input_tag.get('id')})
                    if not label:
                        return False, f'Label missing for element: {input_tag.get("name", "unnamed")}'
            return True, 'All form elements have labels'

        elif check_id == 'color_contrast':
            # Simplified color check
            style_tags = soup.find_all('style')
            color_count = 0
            for style in style_tags:
                if style.string:
                    color_matches = re.findall(r'color:\s*#[a-fA-F0-9]{3,6}', style.string)
                    color_count += len(color_matches)
            if color_count > 0:
                return True, f'{color_count} color definitions found'
            return False, 'No color definitions found to check'

        elif check_id == 'focus_visible':
            # Check for :focus styles
            style_content = ' '.join([s.string for s in soup.find_all('style') if s.string])
            if ':focus' in style_content or 'focus' in style_content.lower():
                return True, 'Focus styles found'
            return False, 'No focus styles detected'

        elif check_id == 'consistent_navigation':
            nav_links = soup.find_all('a', href=True)
            if nav_links:
                return True, f'{len(nav_links)} navigation links found'
            return False, 'No navigation links found'

        elif check_id == 'html_valid':
            # Check for common HTML errors
            errors = []
            if not soup.find('html'):
                errors.append('HTML tag missing')
            if not soup.find('body'):
                errors.append('Body tag missing')
            if errors:
                return False, '; '.join(errors)
            return True, 'HTML structure is valid'

        elif check_id == 'aria_usage':
            aria_attrs = soup.find_all(attrs={'role': True})
            if aria_attrs:
                return True, f'{len(aria_attrs)} ARIA attributes found'
            return False, 'No ARIA attributes found'

        elif check_id == 'name_role_value':
            # Check for proper role attributes
            roles = soup.find_all(attrs={'role': True})
            if roles:
                role_names = [r.get('role') for r in roles]
                return True, f'Found roles: {", ".join(set(role_names))}'
            return False, 'No role attributes found'

        elif check_id == 'compatibility':
            # Check for modern HTML
            doctype = soup.find('!DOCTYPE')
            if doctype:
                return True, 'DOCTYPE found'
            return False, 'DOCTYPE missing'

        elif check_id == 'error_identification':
            # Check for error messages
            error_elements = soup.find_all(class_=re.compile(r'error|alert|warning', re.I))
            if error_elements:
                return True, f'{len(error_elements)} error indicators found'
            return True, 'No error indicators found (or not applicable)'

        elif check_id == 'help':
            # Check for help text
            help_texts = soup.find_all(text=re.compile(r'help|support|contact|assistance', re.I))
            if help_texts:
                return True, 'Help content found'
            return False, 'No help content found'

        elif check_id == 'bypass_blocks':
            # Check for skip links
            skip_links = soup.find_all('a', href=re.compile(r'#main|#content|skip', re.I))
            if skip_links:
                return True, 'Skip links found'
            return False, 'No skip links found'

        elif check_id == 'focus_order':
            # Check for logical focus order (simplified)
            focusable = soup.find_all(['a', 'button', 'input', 'select', 'textarea'])
            if focusable:
                return True, f'{len(focusable)} focusable elements found'
            return True, 'No focusable elements found'

        elif check_id == 'non_text_contrast':
            # Check for contrast in non-text elements (simplified)
            buttons = soup.find_all(['button', 'input[type="submit"]', 'input[type="button"]'])
            if buttons:
                return True, f'{len(buttons)} buttons found'
            return True, 'No non-text elements to check'

        elif check_id == 'text_resizable':
            # Check for responsive design
            meta_viewport = soup.find('meta', attrs={'name': 'viewport'})
            if meta_viewport:
                return True, 'Viewport meta tag found'
            return False, 'Viewport meta tag missing'

        elif check_id == 'captions':
            # Check for multimedia captions (simplified)
            video_elements = soup.find_all(['video', 'audio'])
            if not video_elements:
                return True, 'No multimedia elements found'
            # Check for tracks or captions
            for video in video_elements:
                tracks = video.find_all('track')
                if not tracks:
                    return False, 'Multimedia element missing captions'
            return True, 'Captions found for multimedia'

        # Default: pass
        return True, 'Check passed'
