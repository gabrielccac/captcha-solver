"""Digitação e diagnóstico da tela de credenciamento gov.br."""
from __future__ import annotations

import random
import re
import time
from urllib.parse import urlsplit

from captcha.page_error import PageError as PlaywrightError

SSO_HOST = "sso.acesso.gov.br"
CPF_SELECTOR = 'input[name="accountId"], input#accountId'
LOGIN_ERRORS = {
    "invalid_credentials": "GOV.BR rejected the CPF or password",
    "two_factor_required": "GOV.BR requires a two-step verification code",
}


class LoginError(RuntimeError):
    def __init__(self, code, evidence):
        super().__init__(LOGIN_ERRORS[code])
        self.code = code
        self.evidence = evidence


def login_failure(page):
    if urlsplit(page.url).hostname != SSO_HOST:
        return None
    try:
        for message in page.locator(".br-message:visible").all_inner_texts():
            if (re.search(r"\bERL0003900\b", message)
                    or "usuário e/ou senha inválidos" in message.casefold()):
                provider_code = re.search(r"\bERL[0-9]+\b", message)
                return LoginError("invalid_credentials", {
                    "source": "visible_govbr_message", "selector": ".br-message",
                    "provider_error_code": provider_code[0] if provider_code else None,
                    "message": message.strip(),
                })
        heading = "Confirme sua identidade com a Verificação em duas etapas"
        if (page.locator('input#otpInput[name="otpInput"]:visible').first.is_visible()
                and page.get_by_role("heading", name=heading, exact=True).first.is_visible()):
            return LoginError("two_factor_required", {
                "source": "visible_govbr_otp_challenge", "heading": heading,
                "selector": 'input#otpInput[name="otpInput"]',
            })
    except PlaywrightError:
        # Navigation can replace the document while it is being inspected.
        return None
    return None


def human_type(page, selector, text, *, short_pauses=False):
    loc = page.locator(selector).first
    box = loc.bounding_box(timeout=15000)
    page.mouse.move(box["x"] + box["width"] / 2 + random.uniform(-20, 20),
                    box["y"] + box["height"] / 2 + random.uniform(-3, 3), steps=25)
    page.wait_for_timeout(random.randint(100, 200) if short_pauses else random.randint(300, 700))
    loc.click(timeout=10000)
    page.wait_for_timeout(random.randint(100, 200) if short_pauses else random.randint(400, 900))
    for character in text:
        page.keyboard.type(character, delay=random.randint(90, 220))


def submit_cpf(page, cpf_masked, *, short_pauses=False):
    if short_pauses:
        human_type(page, CPF_SELECTOR, cpf_masked, short_pauses=True)
        entered = page.locator(CPF_SELECTOR).first.input_value()
        if re.sub(r"\D", "", entered) != re.sub(r"\D", "", cpf_masked):
            raise RuntimeError("cpf_input_not_ready")
    else:
        human_type(page, CPF_SELECTOR, cpf_masked)
        page.wait_for_timeout(random.randint(800, 1400))
    button = page.locator('button:has-text("Continuar")').first
    if short_pauses:
        button.wait_for(state="visible", timeout=10000)
        deadline = time.monotonic() + 10
        while not button.is_enabled():
            if time.monotonic() >= deadline:
                raise RuntimeError("cpf_submit_not_ready")
            page.wait_for_timeout(50)
    box = button.bounding_box(timeout=10000)
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, steps=30)
    page.wait_for_timeout(random.randint(100, 200) if short_pauses else random.randint(500, 1000))
    page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)


def submit_password(page, password, *, landing_host, consent_text=None,
                    consent_button="Autorizar", timeout_s=30):
    """Envia a senha e espera o portal de destino.

    `consent_text` é a tela de compartilhamento que aparece depois da senha, com o
    nome do serviço como o gov.br o escreve ("Serviço: Meu INSS - Site"). Serviço
    que já entra direto no destino passa `consent_text=None`.
    """
    human_type(page, 'input[type="password"]', password)
    page.wait_for_timeout(random.randint(600, 1200))
    button = page.locator('button:has-text("Continuar"), button[type="submit"]').first
    box = button.bounding_box(timeout=10000)
    page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2, steps=30)
    page.wait_for_timeout(random.randint(400, 900))
    page.mouse.click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        host = urlsplit(page.url).hostname
        if host == landing_host:
            return
        failure = login_failure(page)
        if failure:
            raise failure
        if (consent_text and host == SSO_HOST
                and page.get_by_text(consent_text, exact=True).is_visible()):
            authorize = page.get_by_role("button", name=consent_button, exact=True)
            if authorize.is_visible():
                authorize.click(timeout=10000)
                page.wait_for_url(lambda url: urlsplit(url).hostname == landing_host,
                                  timeout=30000)
                return
        page.wait_for_timeout(500)
