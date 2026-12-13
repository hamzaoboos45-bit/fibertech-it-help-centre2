#=========================================================
#BLOCK1
#=========================================================
import json 
from datetime import date, datetime, timezone
import re
import uuid
import hashlib
import hmac
import os
import secrets
import time
from datetime import timedelta

from flask import Blueprint, jsonify, request
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from .extensions import db
from .models import Article, Category, HelpRequest, Issue, Subcategory, Tag, TicketStatusHistory
from .serializers import serialize_article
from .models import EmailLoginCode, User
from .security.auth import issue_token, get_claims, require_role
from .security.email import send_email


api = Blueprint("api", __name__)


STAFF_ROLES = {"admin", "analyst", "support"}
USER_ROLES = {"admin", "analyst", "support"}


def require_staff(fn):
    from functools import wraps
    @wraps(fn)
    def wrapper(*args, **kwargs):
        claims = get_claims()
        if not claims or claims.get("role") not in STAFF_ROLES:
            return jsonify({"error": "Unauthorized"}), 401
        bootstrap_email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
        if claims.get("email", "").lower() != bootstrap_email:
            user = User.query.filter_by(email=claims.get("email", "").lower()).first()
            if user is None or user.status != "active" or user.role != claims.get("role"):
                return jsonify({"error": "Unauthorized"}), 401
        return fn(*args, **kwargs)
    return wrapper


def _ticket_status_counts():
    return {
        status: HelpRequest.query.filter_by(status=status).count()
        for status in TICKET_STATUSES
    }

# Simple in-process abuse guard (for single-instance deployments). Use Redis-backed
# limiting before multi-worker/multi-instance production rollout.
_RATE_BUCKETS = {}
_RATE_CLEAN_COUNTER = 0
def _rate_allowed(key, limit, window_seconds):
    global _RATE_CLEAN_COUNTER
    now = time.time()
    _RATE_CLEAN_COUNTER += 1
    if _RATE_CLEAN_COUNTER % 100 == 0:
        for old_key in list(_RATE_BUCKETS):
            if not any(now - stamp < 3600 for stamp in _RATE_BUCKETS[old_key]):
                _RATE_BUCKETS.pop(old_key, None)
    bucket = _RATE_BUCKETS.get(key, [])
    bucket = [stamp for stamp in bucket if now - stamp < window_seconds]
    if len(bucket) >= limit:
        _RATE_BUCKETS[key] = bucket
        return False
    bucket.append(now)
    _RATE_BUCKETS[key] = bucket
    return True

def _otp_digest(email, code):
    secret = os.environ.get("AUTH_SECRET", "dev-secret-not-for-production").encode()
    return hmac.new(secret, f"{email.lower()}:{code}".encode(), hashlib.sha256).hexdigest()


TICKET_STATUSES = (
    "OPEN",
    "REVIEWING",
    "IN_PROGRESS",
    "RESOLVED",
    "CLOSED",
)

TICKET_TRANSITIONS = {
    "OPEN": {"REVIEWING"},
    "REVIEWING": {"IN_PROGRESS"},
    "IN_PROGRESS": {"RESOLVED"},
    "RESOLVED": {"CLOSED"},
    "CLOSED": set(),
}

EMAIL_PATTERN = re.compile(
    r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$",
    re.IGNORECASE,
)

NAME_PATTERN = re.compile(
    r"^(?=.*[^\W\d_])[^\W\d_]+(?:[ '\-][^\W\d_]+)*$",
    re.UNICODE,
)


def validate_person_name(value):
    if not isinstance(value, str):
        return False
    normalized = " ".join(value.strip().split())
    return bool(
        2 <= len(normalized) <= 100
        and NAME_PATTERN.fullmatch(normalized)
    )


def validate_email(value):
    if not isinstance(value, str):
        return False
    normalized = value.strip()
    return bool(
        3 <= len(normalized) <= 255
        and EMAIL_PATTERN.fullmatch(normalized)
    )


def make_ticket_id(request_id, created_at=None):
    created_at = created_at or datetime.now(timezone.utc)
    return f"FT-{created_at.year}-{request_id:06d}"


def serialize_ticket_status_history(history):
    return {
        "status": history.status,
        "note": history.note,
        "createdAt": history.created_at.isoformat(),
    }


def serialize_help_request(help_request, include_private=True, include_history=False):
    payload = {
        "id": help_request.id,
        "ticket_id": help_request.ticket_id,
        "subject": help_request.subject,
        "status": help_request.status,
        "createdAt": help_request.created_at.isoformat(),
        "updatedAt": help_request.updated_at.isoformat(),
    }

    if include_private:
        payload.update({
            "name": help_request.name,
            "email": help_request.email,
            "description": help_request.description,
        })

    if help_request.issue is not None:
        payload["issue"] = {
            "id": help_request.issue.id,
            "name": help_request.issue.name,
            "slug": help_request.issue.slug,
        }

    if include_history:
        payload["statusHistory"] = [
            serialize_ticket_status_history(item)
            for item in help_request.status_history
        ]

    return payload


def resolve_article_issue(category, issue_value=None, article_slug=None, article_title=None):
    """Resolve an issue inside the given category while keeping the legacy article API compatible."""
    if issue_value:
        issue_text = issue_value.strip() if isinstance(issue_value, str) else ""
        if not issue_text:
            return None
        issue = (
            Issue.query
            .join(Subcategory)
            .filter(
                Subcategory.category_id == category.id,
                or_(Issue.slug == issue_text, Issue.name == issue_text),
            )
            .first()
        )
        return issue

    legacy_subcategory = Subcategory.query.filter_by(
        category_id=category.id,
        slug="legacy-knowledge-base",
    ).first()

    if legacy_subcategory is None:
        legacy_subcategory = Subcategory(
            category_id=category.id,
            name="Legacy Knowledge Base",
            slug="legacy-knowledge-base",
            description="Existing knowledge-base content not yet mapped to a frontend issue.",
            is_frontend_visible=False,
        )
        db.session.add(legacy_subcategory)
        db.session.flush()

    issue_slug = f"legacy-{article_slug or 'article'}"
    issue = Issue.query.filter_by(
        subcategory_id=legacy_subcategory.id,
        slug=issue_slug,
    ).first()

    if issue is None:
        issue = Issue(
            subcategory_id=legacy_subcategory.id,
            name=article_title or "Legacy Article",
            slug=issue_slug,
            description="Legacy knowledge-base article.",
            is_frontend_visible=False,
        )
        db.session.add(issue)
        db.session.flush()

    return issue



# =========================================================
# HEALTH
# =========================================================

@api.get("/api/health")
def health():
    return jsonify({"status": "ok"})


# =========================================================
# CREATE ARTICLE
# =========================================================

@api.post("/api/articles")
def create_article():
    if not request.is_json:
        return jsonify(
            {
                "error": "Request body must be JSON"
            }
        ), 400

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(
            {
                "error": "Request body must be a valid JSON object"
            }
        ), 400

    required_fields = [
        "slug",
        "title",
        "summary",
        "body",
        "category",
        "tags",
        "lastUpdated",
    ]

    missing_fields = [
        field
        for field in required_fields
        if field not in data
    ]

    if missing_fields:
        return jsonify(
            {
                "error": "Missing required fields",
                "fields": missing_fields,
            }
        ), 400

    # -------------------------
    # String validation
    # -------------------------

    string_fields = [
        "slug",
        "title",
        "summary",
        "category",
        "lastUpdated",
    ]

    for field in string_fields:
        if not isinstance(data[field], str):
            return jsonify(
                {
                    "error": f"{field} must be a string"
                }
            ), 400

        if not data[field].strip():
            return jsonify(
                {
                    "error": f"{field} cannot be empty"
                }
            ), 400

    slug = data["slug"].strip()
    title = data["title"].strip()
    summary = data["summary"].strip()
    category_name = data["category"].strip()

    # -------------------------
    # Length validation
    # -------------------------

    if len(slug) > 150:
        return jsonify(
            {
                "error": "slug must not exceed 150 characters"
            }
        ), 400

    if len(title) > 200:
        return jsonify(
            {
                "error": "title must not exceed 200 characters"
            }
        ), 400

    # -------------------------
    # Body validation
    # -------------------------

    if not isinstance(data["body"], list):
        return jsonify(
            {
                "error": "body must be an array"
            }
        ), 400

    # -------------------------
    # Tags validation
    # -------------------------

    if not isinstance(data["tags"], list):
        return jsonify(
            {
                "error": "tags must be an array"
            }
        ), 400

    for tag_name in data["tags"]:
        if not isinstance(tag_name, str):
            return jsonify(
                {
                    "error": "Each tag must be a string"
                }
            ), 400

        if not tag_name.strip():
            return jsonify(
                {
                    "error": "Tag names cannot be empty"
                }
            ), 400

    # -------------------------
    # isPublished validation
    # -------------------------

    is_published = data.get("isPublished", True)

    if not isinstance(is_published, bool):
        return jsonify(
            {
                "error": "isPublished must be a boolean"
            }
        ), 400

    # -------------------------
    # Date validation
    # -------------------------

    try:
        last_updated = date.fromisoformat(
            data["lastUpdated"]
        )
    except ValueError:
        return jsonify(
            {
                "error": "lastUpdated must use YYYY-MM-DD format"
            }
        ), 400

    # -------------------------
    # Duplicate slug check
    # -------------------------

    existing_article = Article.query.filter_by(
        slug=slug
    ).first()

    if existing_article is not None:
        return jsonify(
            {
                "error": "Article slug already exists"
            }
        ), 409

    # -------------------------
    # Category lookup
    # -------------------------

    category = Category.query.filter_by(
        name=category_name
    ).first()

    if category is None:
        return jsonify(
            {
                "error": "Category not found"
            }
        ), 404

    # -------------------------
    # Tags lookup
    # -------------------------

    tags = []

    for tag_name in data["tags"]:
        tag_name = tag_name.strip()

        tag = Tag.query.filter_by(
            name=tag_name
        ).first()

        if tag is None:
            return jsonify(
                {
                    "error": f"Tag not found: {tag_name}"
                }
            ), 404

        tags.append(tag)

    # -------------------------
    # Issue (optional for backward compatibility)
    # -------------------------

    if "issue" in data and not isinstance(data["issue"], str):
        return jsonify({"error": "issue must be a string"}), 400

    issue = resolve_article_issue(
        category,
        data.get("issue"),
        article_slug=slug,
        article_title=title,
    )

    if issue is None:
        return jsonify({"error": "Issue not found for category"}), 404

    # -------------------------
    # Create article
    # -------------------------

    article = Article(
        slug=slug,
        title=title,
        summary=summary,
        body=json.dumps(
            data["body"],
            ensure_ascii=False,
        ),
        issue=issue,
        category=category,
        last_updated=last_updated,
        is_published=is_published,
    )

    article.tags = tags

    db.session.add(article)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()

        return jsonify(
            {
                "error": "Article slug already exists"
            }
        ), 409

    return jsonify(
        serialize_article(article)
    ), 201


# =========================================================
# UPDATE ARTICLE
# =========================================================

@api.patch("/api/articles/<slug>")
def update_article(slug):
    article = Article.query.filter_by(
        slug=slug
    ).first()

    if article is None:
        return jsonify(
            {
                "error": "Article not found"
            }
        ), 404

    if not request.is_json:
        return jsonify(
            {
                "error": "Request body must be JSON"
            }
        ), 400

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify(
            {
                "error": "Request body must be a valid JSON object"
            }
        ), 400

    allowed_fields = {
        "slug",
        "title",
        "summary",
        "body",
        "category",
        "subcategory",
        "issue",
        "tags",
        "lastUpdated",
        "isPublished",
    }

    unexpected_fields = [
        field
        for field in data
        if field not in allowed_fields
    ]

    if unexpected_fields:
        return jsonify(
            {
                "error": "Unsupported fields",
                "fields": unexpected_fields,
            }
        ), 400

    if not data:
        return jsonify(
            {
                "error": "Request body cannot be empty"
            }
        ), 400

    # -------------------------
    # Slug
    # -------------------------

    if "slug" in data:
        if not isinstance(data["slug"], str):
            return jsonify(
                {
                    "error": "slug must be a string"
                }
            ), 400

        new_slug = data["slug"].strip()

        if not new_slug:
            return jsonify(
                {
                    "error": "slug cannot be empty"
                }
            ), 400

        if len(new_slug) > 150:
            return jsonify(
                {
                    "error": "slug must not exceed 150 characters"
                }
            ), 400

        existing_article = Article.query.filter(
            Article.slug == new_slug,
            Article.id != article.id,
        ).first()

        if existing_article is not None:
            return jsonify(
                {
                    "error": "Article slug already exists"
                }
            ), 409

        article.slug = new_slug

    # -------------------------
    # Title
    # -------------------------

    if "title" in data:
        if not isinstance(data["title"], str):
            return jsonify(
                {
                    "error": "title must be a string"
                }
            ), 400

        title = data["title"].strip()

        if not title:
            return jsonify(
                {
                    "error": "title cannot be empty"
                }
            ), 400

        if len(title) > 200:
            return jsonify(
                {
                    "error": "title must not exceed 200 characters"
                }
            ), 400

        article.title = title

    # -------------------------
    # Summary
    # -------------------------

    if "summary" in data:
        if not isinstance(data["summary"], str):
            return jsonify(
                {
                    "error": "summary must be a string"
                }
            ), 400

        summary = data["summary"].strip()

        if not summary:
            return jsonify(
                {
                    "error": "summary cannot be empty"
                }
            ), 400

        article.summary = summary

    # -------------------------
    # Body
    # -------------------------

    if "body" in data:
        if not isinstance(data["body"], list):
            return jsonify(
                {
                    "error": "body must be an array"
                }
            ), 400

        article.body = json.dumps(
            data["body"],
            ensure_ascii=False,
        )

    # -------------------------
    # Category
    # -------------------------

    if "category" in data:
        if not isinstance(data["category"], str):
            return jsonify(
                {
                    "error": "category must be a string"
                }
            ), 400

        category_name = data["category"].strip()

        if not category_name:
            return jsonify(
                {
                    "error": "category cannot be empty"
                }
            ), 400

        category = Category.query.filter_by(
            name=category_name
        ).first()

        if category is None:
            return jsonify(
                {
                    "error": "Category not found"
                }
            ), 404

        article.category = category

    # -------------------------
    # Subcategory / Issue
    # -------------------------

    if "subcategory" in data or "issue" in data:
        if "issue" not in data:
            return jsonify({"error": "issue is required when updating subcategory"}), 400
        if not isinstance(data["issue"], str):
            return jsonify({"error": "issue must be a string"}), 400

        issue = resolve_article_issue(
            article.category,
            data["issue"],
        )

        if issue is None:
            return jsonify({"error": "Issue not found for category"}), 404

        if "subcategory" in data:
            if not isinstance(data["subcategory"], str):
                return jsonify({"error": "subcategory must be a string"}), 400
            subcategory_value = data["subcategory"].strip()
            if not subcategory_value or not (issue.subcategory.slug == subcategory_value or issue.subcategory.name == subcategory_value):
                return jsonify({"error": "Issue does not belong to the supplied subcategory"}), 400

        article.issue = issue

    # -------------------------
    # Tags
    # -------------------------

    if "tags" in data:
        if not isinstance(data["tags"], list):
            return jsonify(
                {
                    "error": "tags must be an array"
                }
            ), 400

        tags = []

        for tag_name in data["tags"]:
            if not isinstance(tag_name, str):
                return jsonify(
                    {
                        "error": "Each tag must be a string"
                    }
                ), 400

            tag_name = tag_name.strip()

            if not tag_name:
                return jsonify(
                    {
                        "error": "Tag names cannot be empty"
                    }
                ), 400

            tag = Tag.query.filter_by(
                name=tag_name
            ).first()

            if tag is None:
                return jsonify(
                    {
                        "error": f"Tag not found: {tag_name}"
                    }
                ), 404

            tags.append(tag)

        article.tags = tags

    # -------------------------
    # Last Updated
    # -------------------------

    if "lastUpdated" in data:
        if not isinstance(data["lastUpdated"], str):
            return jsonify(
                {
                    "error": "lastUpdated must be a string"
                }
            ), 400

        try:
            last_updated = date.fromisoformat(
                data["lastUpdated"]
            )
        except ValueError:
            return jsonify(
                {
                    "error": "lastUpdated must use YYYY-MM-DD format"
                }
            ), 400

        article.last_updated = last_updated

    # -------------------------
    # Published Status
    # -------------------------

    if "isPublished" in data:
        if not isinstance(data["isPublished"], bool):
            return jsonify(
                {
                    "error": "isPublished must be a boolean"
                }
            ), 400

        article.is_published = data["isPublished"]

    # -------------------------
    # Save changes
    # -------------------------

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()

        return jsonify(
            {
                "error": "Article slug already exists"
            }
        ), 409

    return jsonify(
        serialize_article(article)
    )


# =========================================================
# DELETE ARTICLE
# =========================================================

@api.delete("/api/articles/<slug>")
def delete_article(slug):
    article = Article.query.filter_by(
        slug=slug
    ).first()

    if article is None:
        return jsonify(
            {
                "error": "Article not found"
            }
        ), 404

    db.session.delete(article)
    db.session.commit()

    return "", 204

# =========================================================
# GET ALL CATEGORIES
# =========================================================

@api.get("/api/categories")
def get_categories():
    categories = Category.query.order_by(
        Category.id
    ).all()

    result = []

    for category in categories:
        result.append(
            {
                "id": category.id,
                "name": category.name,
                "slug": category.slug,
                "description": category.description,
            }
        )

    return jsonify(result)


# =========================================================
# GET CATEGORY BY SLUG
# =========================================================

@api.get("/api/categories/<slug>")
def get_category(slug):
    category = Category.query.filter_by(
        slug=slug
    ).first()

    if category is None:
        return jsonify(
            {
                "error": "Category not found"
            }
        ), 404

    return jsonify(
        {
            "id": category.id,
            "name": category.name,
            "slug": category.slug,
            "description": category.description,
        }
    )


# =========================================================
# GET CATEGORY SUBCATEGORIES
# =========================================================

@api.get("/api/categories/<category_slug>/subcategories")
def get_subcategories(category_slug):
    category = Category.query.filter_by(slug=category_slug).first()
    if category is None:
        return jsonify({"error": "Category not found"}), 404

    result = []
    for item in category.subcategories:
        if not item.is_frontend_visible:
            continue
        result.append({
            "id": item.id,
            "name": item.name,
            "slug": item.slug,
            "description": item.description,
        })
    return jsonify(result)


@api.get("/api/categories/<category_slug>/subcategories/<subcategory_slug>")
def get_subcategory(category_slug, subcategory_slug):
    category = Category.query.filter_by(slug=category_slug).first()
    if category is None:
        return jsonify({"error": "Category not found"}), 404

    subcategory = Subcategory.query.filter_by(
        category_id=category.id,
        slug=subcategory_slug,
        is_frontend_visible=True,
    ).first()
    if subcategory is None:
        return jsonify({"error": "Subcategory not found"}), 404

    return jsonify({
        "id": subcategory.id,
        "name": subcategory.name,
        "slug": subcategory.slug,
        "description": subcategory.description,
    })


@api.get("/api/categories/<category_slug>/subcategories/<subcategory_slug>/issues")
def get_issues(category_slug, subcategory_slug):
    category = Category.query.filter_by(slug=category_slug).first()
    if category is None:
        return jsonify({"error": "Category not found"}), 404

    subcategory = Subcategory.query.filter_by(
        category_id=category.id,
        slug=subcategory_slug,
        is_frontend_visible=True,
    ).first()
    if subcategory is None:
        return jsonify({"error": "Subcategory not found"}), 404

    result = []
    for issue in subcategory.issues:
        if not issue.is_frontend_visible:
            continue
        article = next((a for a in issue.articles if a.is_published), None)
        result.append({
            "id": issue.id,
            "name": issue.name,
            "slug": issue.slug,
            "description": issue.description,
            "article": {"slug": article.slug, "title": article.title} if article else None,
        })
    return jsonify(result)


@api.get("/api/categories/<category_slug>/subcategories/<subcategory_slug>/issues/<issue_slug>")
def get_issue(category_slug, subcategory_slug, issue_slug):
    category = Category.query.filter_by(slug=category_slug).first()
    if category is None:
        return jsonify({"error": "Category not found"}), 404

    subcategory = Subcategory.query.filter_by(
        category_id=category.id,
        slug=subcategory_slug,
        is_frontend_visible=True,
    ).first()
    if subcategory is None:
        return jsonify({"error": "Subcategory not found"}), 404

    issue = Issue.query.filter_by(
        subcategory_id=subcategory.id,
        slug=issue_slug,
        is_frontend_visible=True,
    ).first()
    if issue is None:
        return jsonify({"error": "Issue not found"}), 404

    articles = [a for a in issue.articles if a.is_published]
    return jsonify({
        "id": issue.id,
        "name": issue.name,
        "slug": issue.slug,
        "description": issue.description,
        "articles": [serialize_article(article) for article in articles],
    })


# =========================================================
# GET ALL TAGS
# =========================================================

@api.get("/api/tags")
def get_tags():
    tags = Tag.query.order_by(
        Tag.id
    ).all()

    result = []

    for tag in tags:
        result.append(
            {
                "id": tag.id,
                "name": tag.name,
                "slug": tag.slug,
            }
        )

    return jsonify(result)


# =========================================================
# GET TAG BY SLUG
# =========================================================

@api.get("/api/tags/<slug>")
def get_tag(slug):
    tag = Tag.query.filter_by(
        slug=slug
    ).first()

    if tag is None:
        return jsonify(
            {
                "error": "Tag not found"
            }
        ), 404

    return jsonify(
        {
            "id": tag.id,
            "name": tag.name,
            "slug": tag.slug,
        }
    )


# =========================================================
# CUSTOMER EMAIL OTP + ADMIN AUTHENTICATION
# =========================================================
@api.post("/api/auth/request-code")
def request_email_code():
    if not request.is_json: return jsonify({"error": "JSON required"}), 400
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    if len(os.environ.get("AUTH_SECRET", "")) < 32:
        return jsonify({"error": "AUTH_SECRET must be configured before email verification is enabled."}), 503
    if not validate_email(email): return jsonify({"error": "Valid email required"}), 400
    ip = request.remote_addr or "unknown"
    if not _rate_allowed(f"otp-ip:{ip}", 5, 600) or not _rate_allowed(f"otp-email:{email}", 3, 600):
        return jsonify({"error": "Too many code requests. Try again later."}), 429
    code = f"{secrets.randbelow(1000000):06d}"
    db.session.query(EmailLoginCode).filter_by(email=email).delete()
    record = EmailLoginCode(email=email, code_hash=_otp_digest(email, code), expires_at=datetime.now(timezone.utc) + timedelta(minutes=10), attempts=0)
    db.session.add(record); db.session.commit()
    try:
        send_email(
            email,
            "FIBERTECH Help Centre — Verification Code",
            f"Your verification code is {code}. It expires in 10 minutes. If you did not request this, ignore this email."
        )

    except Exception as e:
        print(f"[EMAIL OTP ERROR] {type(e).__name__}: {e}")

        db.session.delete(record)
        db.session.commit()

        return jsonify({
            "error": "Email service is not configured or delivery failed."
        }), 503

    return jsonify({
        "message": "Verification code sent."
    }), 200
@api.post("/api/auth/verify-code")
def verify_email_code():
    if not request.is_json: return jsonify({"error": "JSON required"}), 400
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower(); code = str(data.get("code", "")).strip()
    if len(os.environ.get("AUTH_SECRET", "")) < 32:
        return jsonify({"error": "AUTH_SECRET must be configured."}), 503
    if not validate_email(email) or not re.fullmatch(r"\d{6}", code): return jsonify({"error": "Invalid email or code"}), 400
    record = EmailLoginCode.query.filter_by(email=email).order_by(EmailLoginCode.created_at.desc()).first()
    if not record: return jsonify({"error": "Code invalid or expired"}), 401
    expires = record.expires_at
    if expires.tzinfo is None: expires = expires.replace(tzinfo=timezone.utc)
    if expires <= datetime.now(timezone.utc) or record.attempts >= 5:
        db.session.delete(record); db.session.commit(); return jsonify({"error": "Code invalid or expired"}), 401
    record.attempts += 1
    if not hmac.compare_digest(record.code_hash, _otp_digest(email, code)):
        db.session.commit(); return jsonify({"error": "Code invalid or expired"}), 401
    db.session.delete(record); db.session.commit()
    return jsonify({"token": issue_token(email, "customer", 3600), "role": "customer", "email": email, "expiresIn": 3600})

@api.post("/api/admin/login")
def admin_login():
    if not request.is_json:
        return jsonify({"error": "JSON required"}), 400
    data = request.get_json(silent=True) or {}
    if not isinstance(data, dict):
        return jsonify({"error": "Invalid request body"}), 400

    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    if not email or not password:
        return jsonify({"error": "Email and password are required"}), 400

    if not _rate_allowed(f"admin-login:{request.remote_addr or 'unknown'}", 5, 600):
        return jsonify({"error": "Too many login attempts. Try again later."}), 429

    configured_email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
    configured_password = os.environ.get("ADMIN_PASSWORD", "")
    secret = os.environ.get("AUTH_SECRET", "")
    if len(secret) < 32:
        return jsonify({"error": "AUTH_SECRET must contain at least 32 characters."}), 503

    # Environment credentials remain the emergency/bootstrap administrator.
    if configured_email and configured_password and hmac.compare_digest(email, configured_email) and hmac.compare_digest(password, configured_password):
        return jsonify({"token": issue_token(email, "admin", 3600), "role": "admin", "email": email, "expiresIn": 3600})

    user = User.query.filter(db.func.lower(User.email) == email).first()
    if user is None or user.status != "active" or not user.check_password(password):
        return jsonify({"error": "Invalid credentials"}), 401

    return jsonify({
        "token": issue_token(user.email, user.role, 3600),
        "role": user.role,
        "email": user.email,
        "name": user.name,
        "expiresIn": 3600,
    })


@api.get("/api/my-tickets")
@require_role("customer")
def my_tickets():
    claims = get_claims()
    tickets = HelpRequest.query.filter(db.func.lower(HelpRequest.email) == claims["email"]).order_by(HelpRequest.id.desc()).all()
    return jsonify([serialize_help_request(item, include_private=True, include_history=True) for item in tickets])

@api.get("/api/admin/tickets")
@require_staff
def admin_tickets():
    tickets = HelpRequest.query.order_by(HelpRequest.id.desc()).all()
    return jsonify([serialize_help_request(item, include_private=True, include_history=True) for item in tickets])


@api.get("/api/admin/dashboard")
@require_staff
def admin_dashboard():
    from datetime import timedelta
    today = datetime.now(timezone.utc).date()
    status_counts = _ticket_status_counts()
    total_tickets = HelpRequest.query.count()
    total_users = User.query.count()
    active_users = User.query.filter_by(status="active").count()
    bootstrap_email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
    if bootstrap_email and User.query.filter(db.func.lower(User.email) == bootstrap_email).first() is None:
        total_users += 1
        active_users += 1
    recent = HelpRequest.query.order_by(HelpRequest.id.desc()).limit(8).all()

    trend = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        count = HelpRequest.query.filter(
            db.func.date(HelpRequest.created_at) == day.isoformat()
        ).count()
        trend.append({"date": day.isoformat(), "label": day.strftime("%a"), "count": count})

    return jsonify({
        "tickets": {
            "total": total_tickets,
            "open": status_counts.get("OPEN", 0),
            "inProgress": status_counts.get("IN_PROGRESS", 0) + status_counts.get("REVIEWING", 0),
            "resolved": status_counts.get("RESOLVED", 0) + status_counts.get("CLOSED", 0),
            "byStatus": status_counts,
            "trend": trend,
        },
        "users": {"total": total_users, "active": active_users},
        "system": {"status": "healthy", "api": "online", "database": "connected"},
        "recentTickets": [serialize_help_request(item, include_private=True, include_history=True) for item in recent],
    })


@api.get("/api/admin/users")
@require_role("admin")
def get_admin_users():
    users = [user.to_dict() for user in User.query.order_by(User.created_at.desc()).all()]
    bootstrap_email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
    if bootstrap_email and not any(user["email"].lower() == bootstrap_email for user in users):
        users.insert(0, {
            "id": None,
            "name": "Environment Administrator",
            "email": bootstrap_email,
            "role": "admin",
            "status": "active",
            "createdAt": None,
            "updatedAt": None,
            "isSystemAccount": True,
        })
    return jsonify(users)


@api.post("/api/admin/users")
@require_role("admin")
def create_admin_user():
    if not request.is_json:
        return jsonify({"error": "JSON required"}), 400
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    role = str(data.get("role", "analyst")).lower()
    if not validate_person_name(name):
        return jsonify({"error": "Enter a valid full name"}), 400
    if not validate_email(email):
        return jsonify({"error": "Enter a valid email address"}), 400
    if len(password) < 12:
        return jsonify({"error": "Password must contain at least 12 characters"}), 400
    if role not in USER_ROLES:
        return jsonify({"error": "Invalid role"}), 400
    if User.query.filter(db.func.lower(User.email) == email).first():
        return jsonify({"error": "A user with this email already exists"}), 409
    user = User(name=name, email=email, role=role, status="active")
    user.set_password(password)
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "A user with this email already exists"}), 409
    return jsonify(user.to_dict()), 201


@api.patch("/api/admin/users/<int:user_id>")
@require_role("admin")
def update_admin_user(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        return jsonify({"error": "User not found"}), 404
    data = request.get_json(silent=True) if request.is_json else None
    if not isinstance(data, dict) or not data:
        return jsonify({"error": "A JSON object with changes is required"}), 400
    allowed = {"name", "email", "role", "status", "password"}
    if set(data) - allowed:
        return jsonify({"error": "Unsupported fields", "fields": sorted(set(data) - allowed)}), 400

    if "name" in data:
        name = str(data["name"]).strip()
        if not validate_person_name(name):
            return jsonify({"error": "Enter a valid full name"}), 400
        user.name = name
    if "email" in data:
        email = str(data["email"]).strip().lower()
        if not validate_email(email):
            return jsonify({"error": "Enter a valid email address"}), 400
        duplicate = User.query.filter(db.func.lower(User.email) == email, User.id != user.id).first()
        if duplicate:
            return jsonify({"error": "A user with this email already exists"}), 409
        user.email = email
    if "role" in data:
        role = str(data["role"]).lower()
        if role not in USER_ROLES:
            return jsonify({"error": "Invalid role"}), 400
        if user.role == "admin" and role != "admin":
            active_admins = User.query.filter_by(role="admin", status="active").count()
            if active_admins <= 1:
                return jsonify({"error": "You cannot remove the last active administrator"}), 409
        user.role = role
    if "status" in data:
        status = str(data["status"]).lower()
        if status not in {"active", "inactive"}:
            return jsonify({"error": "Status must be active or inactive"}), 400
        if user.role == "admin" and status != "active":
            active_admins = User.query.filter_by(role="admin", status="active").count()
            if active_admins <= 1:
                return jsonify({"error": "You cannot deactivate the last active administrator"}), 409
        user.status = status
    if "password" in data:
        password = str(data["password"])
        if len(password) < 12:
            return jsonify({"error": "Password must contain at least 12 characters"}), 400
        user.set_password(password)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "A user with this email already exists"}), 409
    return jsonify(user.to_dict())


@api.delete("/api/admin/users/<int:user_id>")
@require_role("admin")
def delete_admin_user(user_id):
    user = db.session.get(User, user_id)
    if user is None:
        return jsonify({"error": "User not found"}), 404
    if user.role == "admin" and user.status == "active":
        active_admins = User.query.filter_by(role="admin", status="active").count()
        if active_admins <= 1:
            return jsonify({"error": "You cannot delete the last active administrator"}), 409
    db.session.delete(user)
    db.session.commit()
    return jsonify({"message": "User deleted"})


@api.delete("/api/admin/tickets/<int:ticket_id>")
@require_role("admin")
def delete_admin_ticket(ticket_id):
    ticket = db.session.get(HelpRequest, ticket_id)
    if ticket is None:
        return jsonify({"error": "Ticket not found"}), 404
    db.session.delete(ticket)
    db.session.commit()
    return jsonify({"message": "Ticket deleted"})

# =========================================================
# CREATE HELP REQUEST / TICKET
# =========================================================
@api.post("/api/help-requests")
def create_help_request():
    if not _rate_allowed(f"ticket-ip:{request.remote_addr or 'unknown'}", 5, 3600):
        return jsonify({"error": "Ticket submission limit reached. Try again later."}), 429
    if not request.is_json:
        return jsonify({"error": "Request body must be JSON"}), 400

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be a valid JSON object"}), 400

    required_fields = [
        "name",
        "email",
        "subject",
        "description",
    ]

    missing_fields = [
        field
        for field in required_fields
        if field not in data
    ]

    if missing_fields:
        return jsonify({
            "error": "Missing required fields",
            "fields": missing_fields,
        }), 400

    allowed_fields = set(required_fields) | {"issue_id"}
    unexpected_fields = [
        field for field in data if field not in allowed_fields
    ]

    if unexpected_fields:
        return jsonify({
            "error": "Unsupported fields",
            "fields": unexpected_fields,
        }), 400

    limits = {
        "name": 100,
        "email": 255,
        "subject": 200,
        "description": 500,
    }

    values = {}

    for field in required_fields:
        if not isinstance(data[field], str):
            return jsonify({"error": f"{field} must be a string"}), 400

        value = " ".join(data[field].strip().split()) if field == "name" else data[field].strip()

        if not value:
            return jsonify({
                "error": f"{field} cannot be empty",
                "fields": [field],
            }), 400

        if len(value) > limits[field]:
            return jsonify({
                "error": f"{field} must not exceed {limits[field]} characters",
                "fields": [field],
            }), 400

        values[field] = value

    if not validate_person_name(values["name"]):
        return jsonify({
            "error": "Invalid name",
            "fields": ["name"],
        }), 400

    if not validate_email(values["email"]):
        return jsonify({
            "error": "Invalid email address",
            "fields": ["email"],
        }), 400

    if not _rate_allowed(f"ticket-email:{values['email'].lower()}", 5, 3600):
        return jsonify({"error": "Ticket submission limit reached for this email. Try again later."}), 429

    issue = None
    if "issue_id" in data and data["issue_id"] is not None:
        try:
            issue_id = int(data["issue_id"])
        except (TypeError, ValueError):
            return jsonify({"error": "issue_id must be an integer"}), 400

        issue = Issue.query.filter_by(
            id=issue_id,
            is_frontend_visible=True,
        ).first()

        if issue is None:
            return jsonify({"error": "Issue not found"}), 404

    help_request = HelpRequest(
        ticket_id=f"TEMP-{uuid.uuid4().hex[:16]}",
        issue_id=issue.id if issue else None,
        name=values["name"],
        email=values["email"],
        subject=values["subject"],
        description=values["description"],
        status="OPEN",
    )

    try:
        db.session.add(help_request)
        db.session.flush()

        # The database primary key gives every ticket a unique numeric source.
        # The UNIQUE constraint on ticket_id is the final database-level guard.
        help_request.ticket_id = make_ticket_id(help_request.id)

        history = TicketStatusHistory(
            help_request_id=help_request.id,
            status="OPEN",
            note="Ticket submitted",
        )
        db.session.add(history)

        db.session.commit()

    except IntegrityError:
        db.session.rollback()
        return jsonify({
            "error": "Ticket could not be created",
            "message": "A unique ticket identifier conflict occurred. Please try again.",
        }), 409

    return jsonify(
        serialize_help_request(help_request, include_private=True)
    ), 201


# =========================================================
# =========================================================
# GET ALL HELP REQUESTS
# =========================================================
@api.get("/api/help-requests")
@require_role("admin")
def get_help_requests():
    help_requests = HelpRequest.query.order_by(
        HelpRequest.id.desc()
    ).all()

    return jsonify([
        serialize_help_request(item, include_private=True)
        for item in help_requests
    ])


# =========================================================
# GET HELP REQUEST BY EXACT TICKET ID
# =========================================================
@api.get("/api/help-requests/ticket/<ticket_id>")
@require_role("customer")
def get_help_request_by_ticket(ticket_id):
    normalized_ticket_id = ticket_id.strip().upper()

    if not normalized_ticket_id:
        return jsonify({"error": "Ticket ID is required"}), 400

    if not re.fullmatch(r"FT-\d{4}-\d{6}", normalized_ticket_id):
        return jsonify({"error": "Invalid Ticket ID format"}), 400

    help_request = HelpRequest.query.filter_by(
        ticket_id=normalized_ticket_id
    ).first()

    if help_request is None:
        return jsonify({"error": "Ticket not found"}), 404
    claims = get_claims()
    if claims.get("email", "").lower() != help_request.email.lower():
        return jsonify({"error": "Ticket not found"}), 404

    # Email-authenticated ticket owner access.
    return jsonify(
        serialize_help_request(
            help_request,
            include_private=False,
            include_history=True,
        )
    )


# =========================================================
# GET HELP REQUEST BY INTERNAL ID
# =========================================================
@api.get("/api/help-requests/<int:request_id>")
@require_role("admin")
def get_help_request(request_id):
    help_request = db.session.get(
        HelpRequest,
        request_id,
    )

    if help_request is None:
        return jsonify({"error": "Help request not found"}), 404

    return jsonify(
        serialize_help_request(
            help_request,
            include_private=True,
            include_history=True,
        )
    )


# =========================================================
# UPDATE HELP REQUEST / TICKET STATUS
# =========================================================
@api.patch("/api/help-requests/<int:request_id>")
@require_staff
def update_help_request(request_id):
    help_request = db.session.get(
        HelpRequest,
        request_id,
    )

    if help_request is None:
        return jsonify({"error": "Help request not found"}), 404

    if not request.is_json:
        return jsonify({"error": "Request body must be JSON"}), 400

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Request body must be a valid JSON object"}), 400

    allowed_fields = {
        "name",
        "email",
        "subject",
        "description",
        "status",
    }

    unexpected_fields = [
        field for field in data if field not in allowed_fields
    ]

    if unexpected_fields:
        return jsonify({
            "error": "Unsupported fields",
            "fields": unexpected_fields,
        }), 400

    if not data:
        return jsonify({"error": "Request body cannot be empty"}), 400

    limits = {
        "name": 100,
        "email": 255,
        "subject": 200,
        "description": 500,
    }

    old_status = help_request.status
    new_status = old_status

    for field, raw_value in data.items():
        if not isinstance(raw_value, str):
            return jsonify({"error": f"{field} must be a string"}), 400

        value = " ".join(raw_value.strip().split()) if field == "name" else raw_value.strip()

        if not value:
            return jsonify({
                "error": f"{field} cannot be empty",
                "fields": [field],
            }), 400

        if field in limits and len(value) > limits[field]:
            return jsonify({
                "error": f"{field} must not exceed {limits[field]} characters",
                "fields": [field],
            }), 400

        if field == "name" and not validate_person_name(value):
            return jsonify({
                "error": "Invalid name",
                "fields": ["name"],
            }), 400

        if field == "email" and not validate_email(value):
            return jsonify({
                "error": "Invalid email address",
                "fields": ["email"],
            }), 400

        if field == "status":
            value = value.upper()

            if value not in TICKET_STATUSES:
                return jsonify({
                    "error": "Invalid ticket status",
                    "allowedStatuses": list(TICKET_STATUSES),
                }), 400

            new_status = value
            continue

        setattr(help_request, field, value)

    if new_status != old_status:
        allowed_next = TICKET_TRANSITIONS.get(old_status, set())

        if new_status not in allowed_next:
            return jsonify({
                "error": "Invalid ticket status transition",
                "currentStatus": old_status,
                "requestedStatus": new_status,
                "allowedNextStatuses": sorted(allowed_next),
            }), 409

        help_request.status = new_status

        db.session.add(
            TicketStatusHistory(
                help_request_id=help_request.id,
                status=new_status,
                note=f"Ticket status changed to {new_status}",
            )
        )

    db.session.commit()

    return jsonify(
        serialize_help_request(
            help_request,
            include_private=True,
            include_history=True,
        )
    )


# =========================================================
# =========================================================
# GET ALL ARTICLES
# =========================================================
@api.get("/api/articles")
def get_articles():
    category_name = request.args.get("category")
    tag_name = request.args.get("tag")
    published_param = request.args.get("published")
    search = request.args.get("search")

    page_param = request.args.get("page")
    per_page_param = request.args.get("per_page")

    # -------------------------
    # Published filter
    # -------------------------

    if published_param is None:
        is_published = True

    elif published_param.lower() == "true":
        is_published = True

    elif published_param.lower() == "false":
        is_published = False

    else:
        return jsonify(
            {
                "error": "published must be true or false"
            }
        ), 400

    query = Article.query.filter_by(
        is_published=is_published
    )

    # -------------------------
    # Category filter
    # -------------------------

    if category_name:
        category = Category.query.filter_by(
            name=category_name
        ).first()

        if category is None:
            return jsonify(
                {
                    "error": "Category not found"
                }
            ), 404

        query = query.filter_by(
            category_id=category.id
        )

    # -------------------------
    # Subcategory filter
    # -------------------------

    subcategory_name = request.args.get("subcategory")
    issue_name = request.args.get("issue")

    if subcategory_name:
        subcategory = Subcategory.query.filter(
            Subcategory.is_frontend_visible.is_(True),
            or_(Subcategory.name == subcategory_name, Subcategory.slug == subcategory_name),
        ).first()
        if subcategory is None:
            return jsonify({"error": "Subcategory not found"}), 404
        query = query.join(Article.issue).filter(Issue.subcategory_id == subcategory.id)

    # -------------------------
    # Issue filter
    # -------------------------

    if issue_name:
        issue = Issue.query.filter(
            Issue.is_frontend_visible.is_(True),
            or_(Issue.name == issue_name, Issue.slug == issue_name),
        ).first()
        if issue is None:
            return jsonify({"error": "Issue not found"}), 404
        query = query.filter(Article.issue_id == issue.id)

    # -------------------------
    # Tag filter
    # -------------------------

    if tag_name:
        tag = Tag.query.filter_by(
            name=tag_name
        ).first()

        if tag is None:
            return jsonify(
                {
                    "error": "Tag not found"
                }
            ), 404

        query = query.filter(
            Article.tags.any(
                Tag.id == tag.id
            )
        )

    # -------------------------
    # Search
    # -------------------------

    if search:
        search_term = search.strip()

        if search_term:
            search_pattern = f"%{search_term}%"

            query = query.filter(
                or_(
                    Article.title.ilike(search_pattern),
                    Article.summary.ilike(search_pattern),
                    Article.category.has(
                        Category.name.ilike(search_pattern)
                    ),
                    Article.tags.any(
                        Tag.name.ilike(search_pattern)
                    ),
                )
            )

    # -------------------------
    # Pagination detection
    # -------------------------

    pagination_requested = (
        page_param is not None
        or per_page_param is not None
    )

    if pagination_requested:

        # -------------------------
        # Validate page
        # -------------------------

        if page_param is None:
            page = 1
        else:
            try:
                page = int(page_param)
            except ValueError:
                return jsonify(
                    {
                        "error": "page must be an integer"
                    }
                ), 400

            if page < 1:
                return jsonify(
                    {
                        "error": "page must be greater than or equal to 1"
                    }
                ), 400

        # -------------------------
        # Validate per_page
        # -------------------------

        if per_page_param is None:
            per_page = 10
        else:
            try:
                per_page = int(per_page_param)
            except ValueError:
                return jsonify(
                    {
                        "error": "per_page must be an integer"
                    }
                ), 400

            if per_page < 1:
                return jsonify(
                    {
                        "error": "per_page must be greater than or equal to 1"
                    }
                ), 400

            if per_page > 100:
                return jsonify(
                    {
                        "error": "per_page must not exceed 100"
                    }
                ), 400

        # -------------------------
        # Count total
        # -------------------------

        total = query.count()

        # -------------------------
        # Calculate pages
        # -------------------------

        pages = (
            (total + per_page - 1)
            // per_page
        )

        # -------------------------
        # Get current page
        # -------------------------

        articles = (
            query
            .order_by(Article.id)
            .offset((page - 1) * per_page)
            .limit(per_page)
            .all()
        )

        result = [
            serialize_article(article)
            for article in articles
        ]

        return jsonify(
            {
                "data": result,
                "pagination": {
                    "page": page,
                    "per_page": per_page,
                    "total": total,
                    "pages": pages,
                },
            }
        )

    # -------------------------
    # Existing response
    # -------------------------

    articles = query.order_by(
        Article.id
    ).all()

    result = [
        serialize_article(article)
        for article in articles
    ]

    return jsonify(result)


# =========================================================
# GET ARTICLE BY SLUG
# =========================================================

@api.get("/api/articles/<slug>")
def get_article(slug):
    article = Article.query.filter_by(
        slug=slug,
        is_published=True,
    ).first()

    if article is None:
        return jsonify(
            {
                "error": "Article not found"
            }
        ), 404

    return jsonify(
        serialize_article(article)
    )