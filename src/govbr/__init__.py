"""Credenciamento gov.br no navegador, compartilhado pelas automações.

O que é comum a Meu INSS, Comprasnet e CadÚnico: digitar CPF e senha nos campos do
SSO como uma pessoa digitaria, reconhecer as recusas do provedor e esperar a
página de destino. O que muda por serviço são as URLs de autorização, o que
acontece depois do login (colher token, seguir redirect) e a tela de
consentimento — e isso fica com cada automação, não aqui.

Este pacote não resolve captcha: quem dirige o navegador já resolveu antes de
chamar `submit_password`.
"""
from .login import (LOGIN_ERRORS, LoginError, human_type, login_failure,
                    submit_cpf, submit_password)

__all__ = [
    "LOGIN_ERRORS",
    "LoginError",
    "human_type",
    "login_failure",
    "submit_cpf",
    "submit_password",
]
