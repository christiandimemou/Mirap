"""Envoi des notifications et accusés de réception (messagerie officielle MIRAP)."""

import logging

from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string

from .roles import validator_emails

logger = logging.getLogger(__name__)


def _send(subject, body, recipients):
    recipients = [r for r in recipients if r]
    if not recipients:
        return 0
    try:
        return send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, recipients, fail_silently=False)
    except Exception:  # la soumission d'un formulaire ne doit jamais échouer à cause du SMTP
        logger.exception("Échec d'envoi d'e-mail : %s", subject)
        return 0


def send_templated(subject, template, context, recipients):
    body = render_to_string(template, context)
    return _send(subject, body, recipients)


def notify_validators(subject, body):
    return _send(f"[MIRAP — validation] {subject}", body, validator_emails())
