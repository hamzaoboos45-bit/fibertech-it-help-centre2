from app.extensions import db
from app.models import Category, Subcategory, Issue
import re


def slugify(value):
    """Create a stable URL slug for newly introduced taxonomy nodes."""
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


FRONTEND_STRUCTURE = {
    'Hardware': {
        'Computer & Desktop': ["Computer Won't Turn On", 'Slow Computer', 'Freezing or Crashing', 'No Display', 'Hardware Damage', 'Other Computer Issue'],
        'Laptop': ['Laptop Not Turning On', 'Slow Laptop', 'Laptop Overheating', 'Screen Problem', 'Hardware Damage', 'Battery Problem', 'Microphone Problem', 'Keyboard Problem', 'Touchpad Problem', 'Camera Problem', 'Charging Problem'],
        'Printer': ['Printer Not Printing', 'Printer Offline', 'Paper Jam', 'Connection Problem', 'Driver Problem', 'Poor Print Quality', 'Print Queue Stuck', 'Scanner Not Working'],
        'Monitor & Display': ['Monitor Not Turning On', 'No Display', 'No Signal', 'Screen Flickering', 'Wrong Resolution', 'Connection Problem'],
        'Keyboard & Mouse': ['Keyboard Not Working', 'Keys Not Working', 'Mouse Not Working', 'Mouse Not Detected', 'Wireless Connection Problem', 'Battery Problem'],
        'Other Hardware': ['USB Device Problem', 'External Hard Drive Problem', 'Webcam Problem', 'Headset Problem', 'Speaker Problem', 'Docking Station Problem', 'Other Hardware Issue'],
    },
    'Network': {
        'Wi-Fi Issues': ['Cannot Connect to Wi-Fi', 'Weak Wi-Fi Signal', 'Slow Wi-Fi', 'Wi-Fi Keeps Disconnecting', 'Wi-Fi Not Available'],
        'Internet Connection': ['No Internet Connection', 'Slow Internet', 'Intermittent Internet', 'Internet Connection Drops', 'Limited Internet Access'],
        'VPN Access': ['VPN Connection Problem', 'VPN Authentication Problem', 'VPN Credentials Problem', 'VPN Cannot Access Internal Resources', 'VPN Disconnecting'],
        'Network Access': ['Cannot Access Network', 'Shared Folder Access', 'Internal System Access', 'Network Drive Problem', 'Access Authentication Problem'],
        'Network Equipment': ['Router Problem', 'Switch Problem', 'Access Point Problem', 'Network Cable Problem', 'Network Device Offline'],
    },
    'Security': {
        'Password Issues': ['Forgot Password', 'Password Reset', 'Password Expired', 'Password Not Working', 'Password Change Problem'],
        'Account Access': ['Cannot Sign In', 'Account Locked', 'Account Disabled', 'Username Problem', 'Login Problem'],
        'Access Permissions': ['Access Denied', 'Request Access', 'Permission Missing', 'Role & Access Problem', 'Shared Resource Access'],
        'MFA & Authentication': ['Verification Code Problem', 'Authenticator App Problem', 'MFA Setup Problem', 'MFA Device Problem', 'Authentication Failed'],
        'Account Security': ['Suspicious Account Activity', 'Unauthorized Access', 'Security Alert', 'Account Compromised', 'Security Concern'],
    },
    'Software': {
        'Applications': ['Application Not Opening', 'Application Running Slowly', 'Application Crash', 'Application Error', 'Application Installation Problem', 'Application Update Problem', 'Application Configuration Problem'],
        'Operating System': ['Windows Not Starting', 'System Running Slowly', 'Windows Update Problem', 'System Error', 'Driver Problem', 'System Settings Problem'],
        'Software Errors': ['Application Crash', 'Error Message', 'Application Not Responding', 'Unexpected Behaviour', 'Missing File or Component', 'Software Compatibility Error'],
        'Installation & Updates': ['Software Installation', 'Installation Failed', 'Software Update', 'Update Failed', 'Software Repair', 'Compatibility Problem'],
        'Microsoft Office': ['Microsoft Word', 'Microsoft Excel', 'Microsoft PowerPoint', 'Microsoft Outlook', 'Office Activation', 'Office Installation & Updates'],
        'Browser': ['Browser Not Opening', 'Browser Running Slowly', 'Website Not Loading', 'Browser Crash', 'Browser Update Problem', 'Browser Settings Problem'],
    },
    'Other': {
        'General IT Support': ['General IT Assistance', 'IT Service Request', 'IT Issue Not Listed', 'Help With Company Systems', 'Other General IT Support'],
        'Technical Questions': ['Software Question', 'Hardware Question', 'Network Question', 'System Question', 'General IT Question'],
        'System Configuration': ['System Settings', 'Network Configuration', 'Device Configuration', 'Software Configuration', 'Configuration Error'],
        'IT Advice': ['Technology Recommendation', 'Software Recommendation', 'Hardware Recommendation', 'IT Best Practices', 'General IT Guidance'],
        'Other Technical Issue': ['Technical Issue Not Listed', 'Device & Equipment Issue', 'Connectivity Issue', 'System or Application Issue', 'Other Technical Problem'],
    },
}

def seed_frontend_hierarchy():
    """Create the frontend taxonomy without altering existing category/article/tag IDs or slugs."""
    for category_name, subcategories in FRONTEND_STRUCTURE.items():
        category = Category.query.filter_by(name=category_name).first()
        if category is None:
            raise ValueError(f"Category not found: {category_name}")
        for subcategory_name, issue_names in subcategories.items():
            subcategory = Subcategory.query.filter_by(category_id=category.id, name=subcategory_name).first()
            if subcategory is None:
                subcategory = Subcategory(category_id=category.id, name=subcategory_name, slug=slugify(subcategory_name), description=f"{subcategory_name} support under {category_name}.", is_frontend_visible=True)
                db.session.add(subcategory)
                db.session.flush()
            for issue_name in issue_names:
                issue = Issue.query.filter_by(subcategory_id=subcategory.id, name=issue_name).first()
                if issue is None:
                    issue = Issue(subcategory_id=subcategory.id, name=issue_name, slug=slugify(issue_name), description=f"Support for {issue_name.lower()}.", is_frontend_visible=True)
                    db.session.add(issue)
    db.session.flush()

def get_or_create_legacy_issue(article):
    """Keep pre-existing knowledge-base articles under hidden taxonomy nodes when no frontend issue matches."""
    category = article.category
    subcategory = Subcategory.query.filter_by(category_id=category.id, slug="legacy-knowledge-base").first()
    if subcategory is None:
        subcategory = Subcategory(category_id=category.id, name="Legacy Knowledge Base", slug="legacy-knowledge-base", description="Existing knowledge-base content not yet mapped to a frontend issue.", is_frontend_visible=False)
        db.session.add(subcategory)
        db.session.flush()
    issue = Issue.query.filter_by(subcategory_id=subcategory.id, slug=f"legacy-{article.slug}").first()
    if issue is None:
        issue = Issue(subcategory_id=subcategory.id, name=article.title, slug=f"legacy-{article.slug}", description=article.summary, is_frontend_visible=False)
        db.session.add(issue)
        db.session.flush()
    return issue
