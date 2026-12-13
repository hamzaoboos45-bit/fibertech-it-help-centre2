import json
from datetime import date

from app.extensions import db
from app.models import Category, Article, Tag
from app.data.frontend_hierarchy import seed_frontend_hierarchy, get_or_create_legacy_issue


CATEGORY_DESCRIPTIONS = {
    "Hardware": "Help articles for computers, laptops, printers, monitors, keyboards, mice, and other hardware devices.",
    "Network": "Help articles for internet connectivity, Wi-Fi, Ethernet, VPN, routers, and network access.",
    "Security": "Help articles for passwords, accounts, authentication, permissions, phishing, and security incidents.",
    "Software": "Help articles for applications, operating systems, updates, Microsoft Office, and software problems.",
    "Other": "General IT support articles for email, files, meetings, audio, user profiles, settings, and other IT issues.",
}


def get_or_create_category(category_name):
    category = Category.query.filter_by(name=category_name).first()

    if category:
        return category

    category = Category(
        name=category_name,
        slug=category_name.lower().replace(" ", "-"),
        description=CATEGORY_DESCRIPTIONS[category_name],
    )

    db.session.add(category)
    db.session.flush()

    return category


def get_or_create_tag(tag_name):
    tag = Tag.query.filter_by(slug=tag_name).first()

    if tag:
        return tag

    tag = Tag(
        name=tag_name,
        slug=tag_name,
    )

    db.session.add(tag)
    db.session.flush()

    return tag


def find_frontend_issue(article):
    """Return a high-confidence frontend issue match for an existing article."""
    explicit = {
        "computer-wont-turn-on": ("Computer & Desktop", "Computer Won\'t Turn On"),
        "slow-computer": ("Computer & Desktop", "Slow Computer"),
        "computer-no-display": ("Computer & Desktop", "No Display"),
        "computer-freezing": ("Computer & Desktop", "Freezing or Crashing"),
        "laptop-wont-turn-on": ("Laptop", "Laptop Not Turning On"),
        "slow-laptop": ("Laptop", "Slow Laptop"),
        "laptop-overheating": ("Laptop", "Laptop Overheating"),
        "laptop-screen-problem": ("Laptop", "Screen Problem"),
        "laptop-hardware-damage": ("Laptop", "Hardware Damage"),
        "printer-not-printing": ("Printer", "Printer Not Printing"),
        "printer-offline": ("Printer", "Printer Offline"),
        "printer-paper-jam": ("Printer", "Paper Jam"),
        "printer-poor-print-quality": ("Printer", "Poor Print Quality"),
        "monitor-not-turning-on": ("Monitor & Display", "Monitor Not Turning On"),
        "monitor-no-signal": ("Monitor & Display", "No Signal"),
        "screen-flickering": ("Monitor & Display", "Screen Flickering"),
        "incorrect-screen-resolution": ("Monitor & Display", "Wrong Resolution"),
        "keyboard-not-working": ("Keyboard & Mouse", "Keyboard Not Working"),
        "keyboard-keys-not-responding": ("Keyboard & Mouse", "Keys Not Working"),
        "mouse-not-working": ("Keyboard & Mouse", "Mouse Not Working"),
        "wireless-keyboard-mouse-not-connecting": ("Keyboard & Mouse", "Wireless Connection Problem"),
        "usb-device-not-detected": ("Other Hardware", "USB Device Problem"),
        "external-hard-drive-not-detected": ("Other Hardware", "External Hard Drive Problem"),
        "webcam-not-working": ("Other Hardware", "Webcam Problem"),
        "headset-or-speaker-not-working": ("Other Hardware", "Headset Problem"),
        "no-internet-connection": ("Internet Connection", "No Internet Connection"),
        "slow-internet": ("Internet Connection", "Slow Internet"),
        "wifi-not-connecting": ("Wi-Fi Issues", "Cannot Connect to Wi-Fi"),
        "network-cable-problem": ("Network Equipment", "Network Cable Problem"),
        "limited-network-access": ("Internet Connection", "Limited Internet Access"),
        "cannot-access-internal-network": ("Network Access", "Cannot Access Network"),
        "vpn-connection-problem": ("VPN Access", "VPN Connection Problem"),
        "network-keeps-disconnecting": ("Internet Connection", "Internet Connection Drops"),
        "weak-wifi-signal": ("Wi-Fi Issues", "Weak Wi-Fi Signal"),
        "router-connection-problem": ("Network Equipment", "Router Problem"),
        "password-issues": ("Password Issues", "Password Not Working"),
        "cannot-sign-in": ("Account Access", "Cannot Sign In"),
        "account-locked": ("Account Access", "Account Locked"),
        "password-reset-problem": ("Password Issues", "Password Reset"),
        "mfa-setup-problem": ("MFA & Authentication", "MFA Setup Problem"),
        "mfa-code-not-working": ("MFA & Authentication", "Verification Code Problem"),
        "access-permission-problem": ("Access Permissions", "Permission Missing"),
        "unauthorized-access-warning": ("Account Security", "Unauthorized Access"),
        "account-security": ("Account Security", "Security Concern"),
        "application-not-opening": ("Applications", "Application Not Opening"),
        "application-freezing": ("Software Errors", "Application Not Responding"),
        "software-error-message": ("Software Errors", "Error Message"),
        "software-installation-problem": ("Installation & Updates", "Installation Failed"),
        "software-update-problem": ("Installation & Updates", "Update Failed"),
        "windows-update-problem": ("Operating System", "Windows Update Problem"),
        "slow-software-performance": ("Applications", "Application Running Slowly"),
        "microsoft-word-problem": ("Microsoft Office", "Microsoft Word"),
        "microsoft-excel-problem": ("Microsoft Office", "Microsoft Excel"),
        "microsoft-powerpoint-problem": ("Microsoft Office", "Microsoft PowerPoint"),
        "software-not-responding": ("Software Errors", "Application Not Responding"),
        "software-compatibility-problem": ("Software Errors", "Software Compatibility Error"),
        "shared-folder-access": ("Network Access", "Shared Folder Access"),
        "system-settings-problem": ("Operating System", "System Settings Problem"),
        "general-it-support-request": ("General IT Support", "General IT Assistance"),
    }
    target = explicit.get(article.slug)
    if not target:
        return None
    subcategory_name, issue_name = target
    category = article.category
    subcategory = next((s for s in category.subcategories if s.name == subcategory_name and s.is_frontend_visible), None)
    if not subcategory:
        return None
    return next((i for i in subcategory.issues if i.name == issue_name and i.is_frontend_visible), None)


def seed_articles():
    from app.data.articles import articles

    for article_data in articles:
        category = get_or_create_category(
            article_data["category"]
        )

        article = Article.query.filter_by(
            slug=article_data["slug"]
        ).first()

        if article is None:
            article = Article(
                id=article_data["id"],
                slug=article_data["slug"],
                title=article_data["title"],
                summary=article_data["summary"],
                body=json.dumps(
                    article_data["body"],
                    ensure_ascii=False,
                ),
                category_id=category.id,
                last_updated=date.fromisoformat(
                    article_data["lastUpdated"]
                ),
                is_published=True,
            )

            db.session.add(article)

        else:
            article.title = article_data["title"]
            article.summary = article_data["summary"]
            article.body = json.dumps(
                article_data["body"],
                ensure_ascii=False,
            )
            article.category_id = category.id
            article.last_updated = date.fromisoformat(
                article_data["lastUpdated"]
            )

        for tag_name in article_data["tags"]:
            tag = get_or_create_tag(tag_name)

            if tag not in article.tags:
                article.tags.append(tag)

    db.session.commit()


def seed():
    seed_articles()
    seed_frontend_hierarchy()
    for article in Article.query.order_by(Article.id).all():
        issue = find_frontend_issue(article)
        if issue is None:
            issue = get_or_create_legacy_issue(article)
        article.issue = issue
        article.category_id = article.category.id
    db.session.commit()
    print("Seed completed successfully.")