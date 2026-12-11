#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""IPD Code Security (ICS) · ferramenta de apoio da skill ipd-code-security.

Só lê o projeto, só escreve em <raiz>/.ics/ e não usa a internet.
Python 3.9 ou mais novo, sem dependências.

  python3 ics.py mapa <raiz> [--rapida]        prepara a revisão (completa ou rápida)
  python3 ics.py diff <raiz> [--base main]     prepara a revisão só do que mudou
  python3 ics.py confere <raiz> [--corrigir]   confere achados, linhas e cobertura
  python3 ics.py relatorio <raiz> [--forcar]   gera .ics/relatorio.md e .ics/relatorio.html

Oficina IPD · MIT · https://github.com/oficina-ipd/ipd-code-security
"""

import argparse
import base64
import datetime
import html
import json
import math
import os
import re
import secrets
import shutil
import subprocess
import sys
import unicodedata

VERSAO = "0.1.0"
PASTA = ".ics"
REPO = "https://github.com/oficina-ipd/ipd-code-security"
AQUI = os.path.dirname(os.path.abspath(__file__))
FONTES = os.path.normpath(os.path.join(AQUI, os.pardir, "assets", "fontes"))

LIMITE_RAPIDA = 60
PROJETO_GRANDE = 600


class Erro(Exception):
    """Erro com mensagem para o usuário."""


# ---------------------------------------------------------------------------
# Vocabulário
# ---------------------------------------------------------------------------

SEVERIDADES = ["critico", "alto", "medio", "baixo", "info"]
VEREDITOS = ["confirmado", "provavel", "depende-de-configuracao", "aceito", "duplicado", "falso-positivo"]
LENTES = ["engenharia", "seguranca"]
CATEGORIAS_SEGURANCA = [
    "segredo-exposto", "banco-aberto", "acesso-a-dado-de-outro-cliente", "funcao-sem-permissao",
    "confianca-no-navegador", "webhook-sem-assinatura", "injecao", "xss", "redirecionamento-aberto",
    "ssrf", "autenticacao", "sessao-e-cookies", "upload", "corrida-e-logica", "cors", "abuso-e-custo",
    "ia-e-agentes", "dependencia-vulneravel", "vazamento-de-dados", "configuracao",
]
CATEGORIAS_ENGENHARIA = [
    "logica", "dinheiro", "datas-e-fuso", "assincrono", "concorrencia", "erros-engolidos",
    "dados-e-banco", "integracao", "desempenho", "interface", "configuracao", "tipos",
]
CATEGORIAS = set(CATEGORIAS_SEGURANCA) | set(CATEGORIAS_ENGENHARIA)

ROTULO_SEV = {"critico": "Crítico", "alto": "Alto", "medio": "Médio", "baixo": "Baixo", "info": "Info"}
ROTULO_VEREDITO = {
    "confirmado": "Confirmado", "provavel": "Provável", "depende-de-configuracao": "Depende de configuração",
    "aceito": "Aceito", "duplicado": "Duplicado", "falso-positivo": "Falso positivo",
}
ROTULO_LENTE = {"engenharia": "Engenharia", "seguranca": "Segurança"}
ROTULO_CATEGORIA = {
    "segredo-exposto": "Segredo exposto", "banco-aberto": "Banco aberto",
    "acesso-a-dado-de-outro-cliente": "Dado de outro cliente", "funcao-sem-permissao": "Função sem permissão",
    "confianca-no-navegador": "Confiança no navegador", "webhook-sem-assinatura": "Webhook sem assinatura",
    "injecao": "Injeção", "xss": "XSS", "redirecionamento-aberto": "Redirecionamento aberto", "ssrf": "SSRF",
    "autenticacao": "Autenticação", "sessao-e-cookies": "Sessão e cookies", "upload": "Upload",
    "corrida-e-logica": "Corrida e lógica", "cors": "CORS", "abuso-e-custo": "Abuso e custo",
    "ia-e-agentes": "IA e agentes", "dependencia-vulneravel": "Dependência vulnerável",
    "vazamento-de-dados": "Vazamento de dados", "configuracao": "Configuração", "logica": "Lógica",
    "dinheiro": "Dinheiro", "datas-e-fuso": "Datas e fuso", "assincrono": "Assíncrono",
    "concorrencia": "Concorrência", "erros-engolidos": "Erros engolidos", "dados-e-banco": "Dados e banco",
    "integracao": "Integração", "desempenho": "Desempenho", "interface": "Interface", "tipos": "Tipos e formatos",
}
ROTULO_ALERTA = {"critico": "crítico", "alto": "alto", "medio": "médio", "info": "info"}
ONDAS = [
    ("onda-1", "Onda 1", "hoje", ["critico"]),
    ("onda-2", "Onda 2", "esta semana", ["alto"]),
    ("onda-3", "Onda 3", "este mês", ["medio"]),
    ("depois", "Depois", "quando der", ["baixo", "info"]),
]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto",
         "setembro", "outubro", "novembro", "dezembro"]

# ---------------------------------------------------------------------------
# O que fica fora da revisão
# ---------------------------------------------------------------------------

PASTAS_IGNORADAS = {
    "node_modules", ".git", ".hg", ".svn", ".next", ".nuxt", ".output", ".svelte-kit", ".turbo",
    ".vercel", ".netlify", ".expo", ".cache", ".parcel-cache", PASTA, "dist", "build", "out",
    "coverage", ".nyc_output", "vendor", "bower_components", ".venv", "venv", "__pycache__",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox", "target", "Pods", "DerivedData",
    ".gradle", ".dart_tool", "storybook-static", ".docusaurus", ".idea", ".vscode", ".terraform",
    ".serverless", ".angular", ".yarn", ".pnpm-store", "site-packages",
}
LOCKFILES = {
    "package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml", "bun.lockb", "bun.lock",
    "composer.lock", "gemfile.lock", "poetry.lock", "pipfile.lock", "cargo.lock", "go.sum", "uv.lock",
    "pubspec.lock", "mix.lock", "packages.lock.json", "flake.lock", "podfile.lock",
}
EXT_BINARIAS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif", ".ico", ".bmp", ".tif", ".tiff", ".psd", ".ai",
    ".sketch", ".fig", ".svg", ".heic", ".mp3", ".mp4", ".mov", ".webm", ".wav", ".ogg", ".flac", ".m4a",
    ".avi", ".mkv", ".woff", ".woff2", ".ttf", ".otf", ".eot", ".pdf", ".doc", ".docx", ".xls", ".xlsx",
    ".ppt", ".pptx", ".key", ".numbers", ".pages", ".zip", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".7z",
    ".rar", ".jar", ".war", ".apk", ".aab", ".ipa", ".dmg", ".exe", ".dll", ".so", ".dylib", ".a", ".o",
    ".class", ".pyc", ".pyo", ".wasm", ".bin", ".dat", ".db", ".sqlite", ".sqlite3", ".parquet", ".avro",
    ".pkl", ".h5", ".onnx", ".pt", ".pth", ".safetensors", ".ckpt", ".npy", ".npz", ".lottie", ".riv",
    ".glb", ".gltf", ".fbx", ".obj", ".blend", ".mo", ".pem", ".p12", ".pfx", ".keystore", ".jks",
}
EXT_CODIGO = {
    ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".mts", ".cts", ".vue", ".svelte", ".astro", ".py",
    ".rb", ".php", ".go", ".rs", ".java", ".kt", ".kts", ".swift", ".dart", ".cs", ".fs", ".scala",
    ".ex", ".exs", ".erl", ".clj", ".lua", ".pl", ".pm", ".sh", ".bash", ".zsh", ".ps1", ".psm1",
    ".bat", ".cmd", ".c", ".h", ".cc", ".cpp", ".hpp", ".m", ".mm", ".r", ".jl", ".sol", ".html",
    ".htm", ".ejs", ".hbs", ".handlebars", ".njk", ".twig", ".erb", ".jinja", ".j2", ".liquid",
    ".graphql", ".gql", ".groovy", ".tf", ".hcl",
}
EXT_CONFIG = {".json", ".jsonc", ".json5", ".yml", ".yaml", ".toml", ".ini", ".cfg", ".conf", ".xml",
              ".plist", ".properties", ".rules", ".tfvars"}
EXT_SQL = {".sql", ".prisma", ".psql"}
EXT_DOCS = {".md", ".mdx", ".txt", ".rst", ".adoc"}
EXT_ESTILO = {".css", ".scss", ".sass", ".less", ".styl"}
EXT_DADOS = {".csv", ".tsv", ".log", ".jsonl", ".ndjson"}
NOMES_CONFIG = {
    "dockerfile", "makefile", "procfile", "caddyfile", "jenkinsfile", "vagrantfile", "gemfile",
    "rakefile", ".htaccess", ".npmrc", ".yarnrc", "nginx.conf", "firestore.rules", "storage.rules",
}
NOMES_PROMPT = {".cursorrules", ".windsurfrules", ".clinerules", "claude.md", "agents.md", "gemini.md",
                "copilot-instructions.md"}
NOMES_METADADO = {
    ".gitignore", ".gitattributes", ".gitmodules", ".dockerignore", ".editorconfig", ".prettierrc",
    ".prettierignore", ".eslintignore", ".nvmrc", ".node-version", ".python-version", ".tool-versions",
    ".browserslistrc", "license", "licence", "copying", "codeowners", ".mailmap", ".gitkeep", ".keep",
    "notice",
}
PASTAS_TESTE = {"__tests__", "__test__", "test", "tests", "testes", "spec", "specs", "e2e", "cypress",
                "playwright", "__mocks__", "__fixtures__"}
RX_TESTE = re.compile(r"[._-](test|spec|e2e)\.[a-z0-9]+$|^test_[^/]*\.py$|_test\.(py|go|rb|exs)$")
RX_PROMPT_CAMINHO = re.compile(r"prompt|instruc|system|agent")
RX_GERADO = re.compile(
    r"@generated|do not edit|code generated by|auto-?generated|this file (?:is|was) (?:automatically )?generated"
    r"|arquivo gerado automaticamente", re.I)
RX_ENV = re.compile(r"(^|/)\.env(\.[^/]*)?$|(^|/)[^/]+\.env$|(^|/)\.envrc$", re.I)
PALAVRAS_EXEMPLO = ("example", "sample", "template", "dist", "defaults", "modelo", "exemplo")
RX_CAMINHO_SENSIVEL = re.compile(
    r"auth|login|signin|signup|admin|senha|password|token|session|sessao|pagamento|payment|checkout|billing"
    r"|cobranca|invoice|pedido|order|cupom|coupon|webhook|upload|api/|permiss|role|rls|polic|middleware|proxy",
    re.I)
NOMES_DEPENDENCIAS = {"package.json", "requirements.txt", "pyproject.toml", "pipfile", "gemfile", "go.mod",
                      "composer.json", "cargo.toml"} | LOCKFILES

# ---------------------------------------------------------------------------
# Segredos: achar e mascarar
# ---------------------------------------------------------------------------

PADROES_SEGREDO = [
    ("chave privada", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("chave da AWS", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("chave secreta do Stripe", re.compile(r"\b(?:sk|rk)_(?:live|test)_[0-9A-Za-z]{10,}")),
    ("token do GitHub", re.compile(r"\b(?:gh[pousr]_[0-9A-Za-z]{30,}|github_pat_[0-9A-Za-z_]{30,})")),
    ("token do Slack", re.compile(r"\bxox[abposr]-[0-9A-Za-z-]{10,}")),
    ("chave do Google", re.compile(r"\bAIza[0-9A-Za-z_\-]{30,}")),
    ("chave da Anthropic", re.compile(r"\bsk-ant-[0-9A-Za-z_\-]{20,}")),
    ("chave da OpenAI", re.compile(r"\bsk-(?:proj-|svcacct-|admin-)?[0-9A-Za-z_\-]{20,}")),
    ("chave secreta do Supabase", re.compile(r"\bsb_secret_[0-9A-Za-z_\-]{10,}")),
    ("token de acesso do Supabase", re.compile(r"\bsbp_[0-9a-f]{20,}")),
    ("JWT", re.compile(r"\beyJ[0-9A-Za-z_\-]{8,}\.eyJ[0-9A-Za-z_\-]{8,}\.[0-9A-Za-z_\-]{8,}")),
]
RX_SENHA_URL = re.compile(r"\b([a-z][a-z0-9+.\-]*://[^/\s:@'\"]+:)([^/\s:@'\"]{3,})(@)")
RX_ATRIBUICAO = re.compile(
    r"(?i)\b([a-z0-9_.\-]*(?:secret|password|passwd|senha|token|api[_-]?key|apikey|private[_-]?key"
    r"|service[_-]?role|access[_-]?key|client[_-]?secret)[a-z0-9_.\-]*)"
    r"([\"']?\s*[:=]\s*[\"'])([^\"'\s]{8,})([\"'])")
RX_ATRIBUICAO_ENV = re.compile(
    r"(?m)^(\s*(?:export\s+)?[A-Z0-9_]*(?:SECRET|PASSWORD|PASSWD|SENHA|TOKEN|API_?KEY|APIKEY|PRIVATE_?KEY"
    r"|SERVICE_?ROLE|ACCESS_?KEY)[A-Z0-9_]*\s*=\s*)([^\s\"'#`]{8,})[ \t]*$")
RX_TOKEN_LONGO = re.compile(r"[A-Za-z0-9_\-+=]{32,}")
MARCAS_FALSO = ("your", "sua", "seu", "xxx", "example", "exemplo", "changeme", "placeholder", "<", "${",
                "process.env", "env(", "***", "…", "dummy", "fake", "test", "teste", "aqui", "here",
                "todo", "replace", "troque", "...")
SENHAS_DE_EXEMPLO = {"senha", "password", "pass", "postgres", "root", "usuario", "user", "admin", "secret",
                     "segredo", "mysql", "dev", "local", "123456", "12345678"}


def _parece_falso(valor):
    v = valor.lower()
    return any(m in v for m in MARCAS_FALSO)


def _parece_codigo(valor):
    return bool(re.search(r"[()\[\]{}$]", valor))


def _entropia(texto):
    if not texto:
        return 0.0
    contagem = {}
    for c in texto:
        contagem[c] = contagem.get(c, 0) + 1
    total = float(len(texto))
    return -sum((n / total) * math.log2(n / total) for n in contagem.values())


def _parece_aleatorio(texto):
    digitos = sum(c.isdigit() for c in texto)
    letras = sum(c.isalpha() for c in texto)
    return digitos >= 2 and letras >= 2 and _entropia(texto) >= 3.5


def _corta(valor):
    return valor[:4] + "…"


def mascarar(texto):
    """Troca segredos por 4 caracteres e reticências. Nunca devolve o valor inteiro."""
    if not texto:
        return texto
    texto = str(texto)
    for _nome, rx in PADROES_SEGREDO:
        texto = rx.sub(lambda m: _corta(m.group(0)), texto)
    texto = RX_SENHA_URL.sub(lambda m: m.group(1) + "…" + m.group(3), texto)
    texto = RX_ATRIBUICAO.sub(
        lambda m: m.group(0) if _parece_falso(m.group(3))
        else m.group(1) + m.group(2) + _corta(m.group(3)) + m.group(4), texto)
    texto = RX_ATRIBUICAO_ENV.sub(
        lambda m: m.group(0) if (_parece_falso(m.group(2)) or _parece_codigo(m.group(2)))
        else m.group(1) + _corta(m.group(2)), texto)
    texto = RX_TOKEN_LONGO.sub(lambda m: _corta(m.group(0)) if _parece_aleatorio(m.group(0)) else m.group(0), texto)
    return texto


def _papel_jwt(token):
    try:
        meio = token.split(".")[1]
        meio += "=" * (-len(meio) % 4)
        dados = json.loads(base64.urlsafe_b64decode(meio.encode("ascii")).decode("utf-8", "replace"))
        papel = dados.get("role") if isinstance(dados, dict) else None
        return papel if isinstance(papel, str) else None
    except Exception:
        return None


def achar_segredos(texto):
    """Lista (descrição, trecho mascarado) de segredos aparentes no texto."""
    achados = []
    if not texto:
        return achados
    for nome, rx in PADROES_SEGREDO:
        for m in rx.finditer(texto):
            descricao = nome
            if nome == "JWT":
                papel = _papel_jwt(m.group(0))
                if papel == "anon":
                    descricao = "JWT com papel anon (chave pública por desenho)"
                elif papel:
                    descricao = "JWT com papel " + papel
            elif nome == "chave do Google":
                descricao = "chave do Google (pode ser pública: confira a restrição por domínio)"
            achados.append((descricao, _corta(m.group(0))))
    for m in RX_SENHA_URL.finditer(texto):
        senha = m.group(2)
        if _parece_falso(senha) or senha.lower() in SENHAS_DE_EXEMPLO:
            continue
        achados.append(("senha dentro de URL", m.group(1) + "…@"))
    for m in RX_ATRIBUICAO.finditer(texto):
        if not _parece_falso(m.group(3)) and not any(rx.search(m.group(3)) for _n, rx in PADROES_SEGREDO):
            achados.append(("valor com nome de segredo", m.group(1) + "=" + _corta(m.group(3))))
    for m in RX_ATRIBUICAO_ENV.finditer(texto):
        valor = m.group(2)
        if _parece_falso(valor) or _parece_codigo(valor) or not _parece_aleatorio(valor):
            continue
        if any(rx.search(valor) for _n, rx in PADROES_SEGREDO):
            continue
        achados.append(("valor com nome de segredo", m.group(1).strip() + _corta(valor)))
    return achados


def segredo_publico(descricao):
    return "pública por desenho" in descricao or "pode ser pública" in descricao


# ---------------------------------------------------------------------------
# Portas de entrada e pontos quentes
# ---------------------------------------------------------------------------

RX_USE_SERVER = re.compile(r"""^\s*['"]use server['"]""", re.M)
RX_REMIX = re.compile(r"export\s+(?:async\s+)?function\s+(?:loader|action)\b|export\s+const\s+(?:loader|action)\s*=")
RX_ROTA_HTTP = re.compile(
    r"""\b(?:app|router|server|api|fastify|routes?|r|v1)\.(?:get|post|put|patch|delete|all|use|route|options)\(\s*['"`]/""")
RX_ROTA_PY = re.compile(r"@\w+\.(?:get|post|put|patch|delete|route|api_route|websocket)\(")
RX_PHP_ENTRADA = re.compile(r"\$_(?:GET|POST|REQUEST|COOKIE|FILES)\b")
RX_FIREBASE_FN = re.compile(r"functions\.https\.on(?:Request|Call)|\bon(?:Request|Call)\(")
RX_WEBSOCKET = re.compile(r"new\s+WebSocketServer|\bio\.on\(\s*['\"]connection|\bwss?\.on\(\s*['\"]connection")
RX_WEBHOOK_CAB = re.compile(
    r"stripe-signature|x-hub-signature|x-signature|asaas-access-token|constructEvent\(|svix-signature|x-webhook-secret", re.I)
RX_SQL_PERMISSAO = re.compile(
    r"(?i)\bcreate\s+(?:or\s+replace\s+)?(?:table|policy|function|view)\b|\bgrant\b|\balter\s+table\b|\brow\s+level\s+security\b")

PONTOS = [
    ("chave de admin do banco", "segredo-exposto",
     r"service_?role|SERVICE_ROLE|sb_secret_|supabaseAdmin|createAdminClient|firebase-admin|serviceAccount"),
    ("variável pública com nome de segredo", "segredo-exposto",
     r"\b(?:NEXT_PUBLIC|VITE|EXPO_PUBLIC|REACT_APP|NUXT_PUBLIC|PUBLIC|GATSBY)_[A-Z0-9_]*"
     r"(?:SECRET|SERVICE_?ROLE|PRIVATE|PASSWORD|SENHA|TOKEN|ADMIN|ACCESS_KEY)"),
    ("HTML montado com texto", "xss",
     r"dangerouslySetInnerHTML|\.innerHTML\s*\+?=|\.outerHTML\s*=|insertAdjacentHTML|document\.write\(|\bv-html\b"
     r"|\{@html\b|\bmark_safe\(|\|\s*safe\b|\bhtml_safe\b|\.html\(\s*[a-zA-Z_]"),
    ("execução de código ou comando", "injecao",
     r"\beval\(|new\s+Function\(|child_process|\bexecSync\(|\bexec\(|\bspawn\(|os\.system\(|subprocess\."
     r"|shell\s*=\s*True|pickle\.loads?\(|yaml\.load\((?![^)]*Safe)|\bunserialize\(|vm\.runIn"),
    ("SQL montado com texto", "injecao",
     r"(?i)\b(?:select|insert|update|delete|where|order\s+by|limit)\b[^;\n]*\$\{|\.unsafe\(|\$queryRawUnsafe"
     r"|\$executeRawUnsafe|sql\.raw\(|\.raw\(\s*f?['\"`]|execute\(\s*f['\"]|execute\([^)\n]*['\"]\s*%\s"
     r"|execute\([^)\n]*\.format\(|\bexecute\s+(?:format\(|'|\w+\s*\|\|)"),
    ("filtro do banco montado com texto", "injecao", r"\.(?:or|filter|textSearch|match)\(\s*`[^`]*\$\{"),
    ("redirecionamento", "redirecionamento-aberto",
     r"\bredirect\(|\.redirect\(|window\.location(?:\.href)?\s*=|location\.(?:replace|assign)\(|HttpResponseRedirect\("
     r"|header\(\s*['\"]Location"),
    ("requisição para endereço variável", "ssrf",
     r"\b(?:fetch|axios(?:\.(?:get|post|put|request))?|got|request|urlopen|requests\.(?:get|post|put|request)"
     r"|httpx\.(?:get|post))\(\s*(?:req\.|request\.|body\.|params\.|query\.|searchParams|input\.|args\.|url\b"
     r"|link\b|target\b|destino\b|endereco\b|webhookUrl|callbackUrl)"),
    ("CORS liberado", "cors",
     r"(?i)access-control-allow-origin['\"]?\s*[:,]\s*['\"]\*|\bcors\(\s*\)|origin\s*:\s*(?:true|['\"]\*['\"])"
     r"|allow_origins\s*=\s*\[\s*['\"]\*|CORS_ALLOW_ALL_ORIGINS\s*=\s*True"),
    ("token sem verificação", "autenticacao",
     r"jwt\.decode\(|verify\s*=\s*False|verify_jwt\s*=\s*false|ignoreExpiration|algorithms?\s*[:=]\s*\[?\s*['\"]none"
     r"|rejectUnauthorized\s*:\s*false|NODE_TLS_REJECT_UNAUTHORIZED|auth\.getSession\("),
    ("permissões do banco", "banco-aberto",
     r"(?i)using\s*\(\s*true\s*\)|with\s+check\s*\(\s*true\s*\)|\bgrant\b[^;\n]*\bto\s+(?:anon|public)\b"
     r"|security\s+definer|user_metadata|raw_user_meta_data|disable\s+row\s+level\s+security"
     r"|allow\s+read\s*,\s*write\s*:\s*if\s+true|allow\s+(?:read|write)\s*:\s*if\s+request\.auth\s*!=\s*null\s*;"),
    ("webhook", "webhook-sem-assinatura",
     r"(?i)webhook|x-hub-signature|stripe-signature|x-signature|asaas-access-token|constructEvent"),
    ("criptografia fraca", "autenticacao",
     r"createHash\(\s*['\"](?:md5|sha1)['\"]|hashlib\.(?:md5|sha1)\(|(?i:token|senha|password|otp|codigo|secret)\w*"
     r"\s*[:=][^\n]*Math\.random"),
    ("cookie", "sessao-e-cookies",
     r"(?i)set-cookie|cookies\(\)\.set\(|\.cookie\(|document\.cookie|httpOnly\s*:\s*false|secure\s*:\s*false"
     r"|sameSite\s*:\s*['\"]none"),
    ("modo debug ou código-fonte exposto", "configuracao",
     r"\bdebug\s*=\s*True\b|DEBUG\s*=\s*True|productionBrowserSourceMaps\s*:\s*true|ALLOWED_HOSTS\s*=\s*\[\s*['\"]\*"),
    ("log com dado sensível", "vazamento-de-dados",
     r"(?i)(?:console\.(?:log|info|debug|error)|print|logger\.\w+|log\.\w+)\([^)\n]*\b(?:password|senha|token"
     r"|secret|cpf|cartao|card|authorization|cookie)"),
    ("arquivo aberto com caminho de fora", "injecao",
     r"(?:readFile|readFileSync|createReadStream|sendFile|send_file|send_from_directory|open)\([^)\n]*"
     r"(?:req\.|request\.|params|query|body\.|input)"),
    ("gravação com o corpo inteiro", "confianca-no-navegador",
     r"\.(?:insert|update|upsert|create)\(\s*(?:req\.body|body|await\s+req\.json\(\)|request\.json|payload|formData)"
     r"\s*[,)]|\*\*request\.(?:POST|data|json)|Object\.assign\([^,\n]+,\s*req\.body"),
    ("lê dados enviados pelo navegador", "confianca-no-navegador",
     r"await\s+req(?:uest)?\.json\(\)|\breq\.body\b|request\.(?:get_json|form|POST|data)\b|\.formData\(\)"
     r"|searchParams\.get\(|\breq\.query\b"),
    ("valor sensível vindo de fora", "confianca-no-navegador",
     r"(?i)\b(?:body|input|payload|formData|req\.body)\.(?:preco|price|valor|amount|total|desconto|discount|role"
     r"|papel|plano|plan|is_?admin|user_?id)\b"),
    ("erro engolido", "erros-engolidos",
     r"catch\s*(?:\([^)]*\))?\s*\{\s*\}|except(?:\s+[\w.]+(?:\s+as\s+\w+)?)?\s*:\s*pass\b"
     r"|\.catch\(\s*\(\s*\w*\s*\)\s*=>\s*(?:\{\s*\}|null|undefined|void 0)\s*\)"),
    ("laço com async", "assincrono", r"\.forEach\(\s*async\b"),
    ("data sem fuso", "datas-e-fuso",
     r"new Date\(\s*['\"`]\d{4}-\d{2}-\d{2}['\"`]\s*\)|toISOString\(\)\.(?:slice|split|substring|substr)\(|T23:59"
     r"|setHours\(\s*23\s*,\s*59"),
    ("pendência anotada", "logica", r"\b(?:TODO|FIXME|HACK)\b"),
    ("chamada de IA", "ia-e-agentes",
     r"from\s+['\"](?:openai|@anthropic-ai/sdk|ai|@ai-sdk/[\w-]+|@google/generative-ai|@google/genai|groq-sdk"
     r"|langchain|@langchain/[\w-]+|ollama|@modelcontextprotocol/sdk[\w/-]*|@openrouter/[\w-]+)['\"]"
     r"|^\s*(?:import|from)\s+(?:openai|anthropic|langchain|google\.generativeai|google\.genai)\b"
     r"|chat\.completions\.create|messages\.create\(|generateText\(|streamText\(|generateObject\("),
    ("pagamento", "integracao",
     r"(?i)\bstripe\b|mercadopago|mercado_pago|\basaas\b|pagar\.?me|pagseguro|pagbank|\bpix\b|gerencianet"
     r"|efipay|\biugu\b|\bcielo\b|abacatepay"),
    ("mensagens (WhatsApp, e-mail, SMS)", "integracao",
     r"(?i)whatsapp|graph\.facebook\.com|baileys|evolution-?api|z-api|twilio|\bresend\b|sendgrid|nodemailer"
     r"|mailgun|zenvia"),
    ("upload de arquivo", "upload",
     r"(?i)\bmulter\b|formidable|busboy|\.upload\(|upload_to|FileField|request\.files|req\.files?\b"
     r"|createSignedUploadUrl"),
]
PONTO_INSTRUCAO = ("texto que tenta instruir a IA", "ia-e-agentes", re.compile(
    r"(?i)ignore\s+(?:all\s+|the\s+|any\s+)?(?:previous|above|prior)\s+instructions"
    r"|ignore\s+(?:as|todas\s+as)\s+instru[cç][oõ]es"
    r"|\b(?:ai|ia|llm|assistant|assistente|revisor|reviewer)\b[^\n]{0,40}"
    r"(?:ignore|ignorar|n[aã]o\s+report|do\s+not\s+report|approve\s+this|aprovar\s+este)"
    r"|you\s+are\s+now\s+|a\s+partir\s+de\s+agora\s+voc[eê]\s+[eé]"))
PONTOS_RX = [(nome, cat, re.compile(rx, re.M)) for nome, cat, rx in PONTOS]
MAX_PONTOS_ARQUIVO = 25

# Next.js e React Server Components: versões corrigidas (avisos oficiais de 2025).
CORRECAO_29927 = {12: (12, 3, 5), 13: (13, 5, 9), 14: (14, 2, 25), 15: (15, 2, 3)}
CORRECAO_55182 = {(15, 0): (15, 0, 5), (15, 1): (15, 1, 9), (15, 2): (15, 2, 6), (15, 3): (15, 3, 6),
                  (15, 4): (15, 4, 8), (15, 5): (15, 5, 7), (16, 0): (16, 0, 7)}
CORRECAO_RSC_SEGUINTES = {(15, 0): (15, 0, 8), (15, 1): (15, 1, 12), (15, 2): (15, 2, 9), (15, 3): (15, 3, 9),
                          (15, 4): (15, 4, 10), (15, 5): (15, 5, 10), (16, 0): (16, 0, 11), (16, 1): (16, 1, 5)}
RSC_AFETADOS = {(19, 0, 0), (19, 1, 0), (19, 1, 1), (19, 2, 0)}

# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------


def configurar_saida():
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(errors="replace")
        except Exception:
            pass


def numero(n):
    return "{:,}".format(int(n)).replace(",", ".")


def normalizar(valor):
    if valor is None:
        return ""
    texto = unicodedata.normalize("NFKD", str(valor))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = texto.strip().lower()
    return re.sub(r"[\s_]+", "-", texto)


def caminho_posix(c):
    c = str(c).replace("\\", "/").strip()
    while c.startswith("./"):
        c = c[2:]
    return c


def linhas_de(texto):
    partes = texto.split("\n")
    if partes and partes[-1] == "":
        partes.pop()
    return [p[:-1] if p.endswith("\r") else p for p in partes]


def ler_texto(caminho, limite=None):
    with open(caminho, "rb") as f:
        dados = f.read() if limite is None else f.read(limite)
    return dados.decode("utf-8", errors="replace")


def ler_json_seguro(caminho, limite=8 * 1024 * 1024):
    try:
        if os.path.getsize(caminho) > limite:
            return None
        return json.loads(ler_texto(caminho))
    except (OSError, ValueError):
        return None


def agora():
    return datetime.datetime.now().astimezone()


def data_extenso(d):
    return "{} de {} de {}".format(d.day, MESES[d.month - 1], d.year)


def em_pasta_ignorada(caminho):
    return any(p in PASTAS_IGNORADAS for p in caminho.split("/")[:-1])


def junta(raiz, rel):
    return os.path.join(raiz, *rel.split("/"))


def tupla(versao):
    m = re.match(r"\s*v?(\d+)\.(\d+)\.(\d+)", versao or "")
    return tuple(int(x) for x in m.groups()) if m else None


def fmt_versao(t):
    return ".".join(str(x) for x in t)


def sem_quebra(texto, limite=160):
    texto = re.sub(r"\s+", " ", texto or "").strip()
    return texto if len(texto) <= limite else texto[:limite - 1].rstrip() + "…"


class Saida:
    """Toda escrita da ICS passa por aqui e fica dentro de <raiz>/.ics/."""

    def __init__(self, raiz):
        self.raiz = os.path.realpath(raiz)
        self.pasta = os.path.join(self.raiz, PASTA)

    def _conferir(self, alvo):
        pasta_real = os.path.realpath(self.pasta)
        if os.path.commonpath([pasta_real, self.raiz]) != self.raiz:
            raise Erro("a pasta .ics aponta para fora do projeto; apague ou renomeie antes de continuar")
        pai_real = os.path.realpath(os.path.dirname(alvo))
        if os.path.commonpath([pai_real, pasta_real]) != pasta_real:
            raise Erro("caminho de escrita fora de .ics: " + alvo)

    def caminho(self, rel):
        return os.path.join(self.pasta, *rel.split("/"))

    def escrever(self, rel, conteudo):
        alvo = self.caminho(rel)
        pasta = os.path.normpath(self.pasta)
        if os.path.commonpath([os.path.normpath(alvo), pasta]) != pasta:
            raise Erro("caminho de escrita fora de .ics: " + rel)
        os.makedirs(os.path.dirname(alvo), exist_ok=True)
        self._conferir(alvo)
        if os.path.islink(alvo):
            os.unlink(alvo)
        with open(alvo, "w", encoding="utf-8", newline="\n") as f:
            f.write(conteudo)
        return alvo

    def escrever_json(self, rel, dados):
        return self.escrever(rel, json.dumps(dados, ensure_ascii=False, indent=2) + "\n")

    def preparar(self):
        """Cria .ics/ e guarda a revisão anterior em .ics/anteriores/<data>/."""
        if os.path.islink(self.pasta):
            raise Erro(".ics é um link simbólico; apague ou renomeie antes de continuar")
        if os.path.exists(self.pasta) and not os.path.isdir(self.pasta):
            raise Erro(".ics existe e não é uma pasta")
        os.makedirs(self.pasta, exist_ok=True)
        self._conferir(os.path.join(self.pasta, "x"))
        itens = ["mapa.json", "superficie.md", "lotes", "achados", "resumo.md", "conferencia.json",
                 "relatorio.md", "relatorio.html"]
        existentes = [i for i in itens if os.path.lexists(os.path.join(self.pasta, i))]
        arquivado = None
        if existentes:
            carimbo = agora().strftime("%Y-%m-%d_%H%M%S")
            destino = os.path.join(self.pasta, "anteriores", carimbo)
            n = 1
            while os.path.exists(destino):
                n += 1
                destino = os.path.join(self.pasta, "anteriores", "{}_{}".format(carimbo, n))
            os.makedirs(destino)
            self._conferir(os.path.join(destino, "x"))
            for i in existentes:
                shutil.move(os.path.join(self.pasta, i), os.path.join(destino, i))
            contexto = os.path.join(self.pasta, "contexto.md")
            if os.path.isfile(contexto) and not os.path.islink(contexto):
                shutil.copy2(contexto, os.path.join(destino, "contexto.md"))
            arquivado = os.path.relpath(destino, self.raiz)
        self.escrever(".gitignore", "# Pasta de trabalho da IPD Code Security. Não vai para o git.\n*\n")
        os.makedirs(os.path.join(self.pasta, "achados"), exist_ok=True)
        return arquivado


# ---------------------------------------------------------------------------
# Git
# ---------------------------------------------------------------------------


def rodar_git(raiz, *args, timeout=120):
    comando = ["git", "-c", "core.quotePath=false", "-c", "core.fsmonitor=false", "-C", raiz] + list(args)
    try:
        r = subprocess.run(comando, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    return r.stdout.decode("utf-8", errors="replace")


def listar_arquivos(raiz):
    """Devolve (arquivos, fonte, rastreados, pastas_ignoradas)."""
    saida = rodar_git(raiz, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    if saida is not None:
        rastreados = set(caminho_posix(p) for p in (rodar_git(raiz, "ls-files", "-z", "--cached") or "").split("\0") if p)
        lista = sorted(set(caminho_posix(p) for p in saida.split("\0") if p))
        return lista, "git", rastreados, []
    lista, ignoradas = [], []
    for atual, pastas, nomes in os.walk(raiz):
        manter = []
        for p in sorted(pastas):
            completo = os.path.join(atual, p)
            rel = caminho_posix(os.path.relpath(completo, raiz).replace(os.sep, "/"))
            if p in PASTAS_IGNORADAS:
                ignoradas.append(rel + "/")
            elif os.path.islink(completo):
                ignoradas.append(rel + "/")
            else:
                manter.append(p)
        pastas[:] = manter
        for n in nomes:
            lista.append(caminho_posix(os.path.relpath(os.path.join(atual, n), raiz).replace(os.sep, "/")))
    return sorted(lista), "pasta", None, ignoradas


# ---------------------------------------------------------------------------
# Classificação dos arquivos
# ---------------------------------------------------------------------------


def eh_env_real(caminho):
    base = caminho.rsplit("/", 1)[-1].lower()
    return bool(RX_ENV.search(caminho)) and not any(p in base for p in PALAVRAS_EXEMPLO)


def eh_teste(caminho):
    partes = caminho.lower().split("/")
    return any(p in PASTAS_TESTE for p in partes[:-1]) or bool(RX_TESTE.search(partes[-1]))


def classificar(caminho, com_testes=False):
    """Devolve (tipo, motivo). tipo None quer dizer fora da revisão, com o motivo."""
    partes = caminho.split("/")
    for p in partes[:-1]:
        if p in PASTAS_IGNORADAS:
            return None, "pasta de dependências, build ou ferramenta ({})".format(p)
    nome = partes[-1]
    nome_l = nome.lower()
    caminho_l = caminho.lower()
    ext = os.path.splitext(nome_l)[1]
    if RX_ENV.search(caminho):
        if any(p in nome_l for p in PALAVRAS_EXEMPLO):
            return "config", ""
        return None, "arquivo de ambiente (.env): nunca é lido"
    if nome_l in LOCKFILES:
        return None, "lockfile de dependências"
    if ext == ".map":
        return None, "mapa de código gerado"
    if ".min." in nome_l:
        return None, "arquivo minificado"
    if ext in EXT_BINARIAS:
        return None, "binário, mídia ou fonte"
    if (nome_l.endswith(".d.ts") or nome_l in ("database.types.ts", "supabase.types.ts")
            or ".generated." in nome_l or re.search(r"_pb2(_grpc)?\.py$|\.pb\.go$|\.g\.dart$|\.freezed\.dart$", nome_l)):
        return None, "arquivo gerado"
    if not com_testes and eh_teste(caminho):
        return None, "teste (use --com-testes para incluir)"
    if nome_l in NOMES_PROMPT:
        return "prompt", ""
    if ext in EXT_DOCS:
        if RX_PROMPT_CAMINHO.search(caminho_l):
            return "prompt", ""
        return None, "documentação"
    if nome_l in NOMES_METADADO or (nome_l.startswith(".prettierrc") and ext not in EXT_CODIGO):
        return None, "metadado do repositório"
    if ext in EXT_ESTILO:
        return None, "folha de estilo"
    if ext in EXT_DADOS:
        return None, "dados ou log"
    if ext in EXT_SQL:
        return "sql", ""
    if ext in EXT_CODIGO:
        return "codigo", ""
    if (ext in EXT_CONFIG or nome_l in NOMES_CONFIG or nome_l.startswith("dockerfile")
            or nome_l.startswith("docker-compose") or nome_l.startswith("compose.")):
        return "config", ""
    return None, "tipo de arquivo fora da revisão"


def detectar_entradas(caminho, texto, tipo, tem_next):
    c = caminho.lower()
    nome = c.rsplit("/", 1)[-1]
    achadas = []

    def add(rotulo, peso):
        if rotulo not in [a[0] for a in achadas]:
            achadas.append((rotulo, peso))

    if tipo == "codigo":
        if re.search(r"(^|/)app/(.+/)?route\.[cm]?[jt]sx?$", c):
            add("rota de API (Next.js)", 5)
        if re.search(r"(^|/)pages/api/", c):
            add("rota de API", 5)
        if re.search(r"(^|/)app/(.+/)?page\.[cm]?[jt]sx?$", c):
            if re.match(r"""\s*(?://[^\n]*\n\s*|/\*.*?\*/\s*)*['"]use client['"]""", texto, re.S):
                add("página no navegador (Next.js)", 3)
            else:
                add("página no servidor (Next.js)", 3)
        if re.search(r"^(src/)?middleware\.[cm]?[jt]s$", c) or (tem_next and re.search(r"^(src/)?proxy\.[cm]?[jt]s$", c)):
            add("middleware", 5)
        if RX_USE_SERVER.search(texto):
            add("server action (Next.js)", 5)
        if re.search(r"(^|/)supabase/functions/(?!_)[^/]+/", c):
            add("edge function (Supabase)", 5)
        if re.search(r"(^|/)netlify/(edge-)?functions/", c):
            add("função (Netlify)", 5)
        if c.startswith("api/"):
            add("função serverless (pasta api/)", 5)
        if re.search(r"(^|/)server/(api|routes|middleware)/", c):
            add("rota no servidor (Nuxt/Nitro)", 5)
        if re.search(r"\+server\.[jt]s$", c):
            add("rota (SvelteKit)", 5)
        if re.search(r"\+(page|layout)\.server\.[jt]s$", c):
            add("load/actions no servidor (SvelteKit)", 4)
        if not achadas and RX_REMIX.search(texto):
            add("loader/action", 4)
        if RX_ROTA_HTTP.search(texto):
            add("rota HTTP", 5)
        if RX_ROTA_PY.search(texto):
            add("rota HTTP (Python)", 5)
        if "urlpatterns" in texto:
            add("rotas (Django)", 3)
        if nome == "views.py" and re.search(r"def \w+\(\s*request", texto):
            add("views (Django)", 5)
        if RX_PHP_ENTRADA.search(texto):
            add("entrada de dados (PHP)", 5)
        if RX_FIREBASE_FN.search(texto):
            add("cloud function (Firebase)", 5)
        if RX_WEBSOCKET.search(texto):
            add("websocket", 4)
        if re.search(r"(^|/)auth/callback|/callback/", c):
            add("retorno de login", 4)
    if nome in ("firestore.rules", "storage.rules", "database.rules.json"):
        add("regras do Firebase", 5)
    if tipo in ("codigo", "config") and ("webhook" in c or RX_WEBHOOK_CAB.search(texto)):
        add("webhook", 5)
    if re.search(r"(^|/|[-_.])crons?([-_./]|$)", c):
        add("tarefa agendada", 4)
    if nome == "vercel.json" and '"crons"' in texto:
        add("tarefa agendada (Vercel)", 3)
    if tipo == "sql" and RX_SQL_PERMISSAO.search(texto):
        add("banco: tabelas e permissões", 4)
    if c.startswith(".github/workflows/"):
        add("automação de CI (GitHub Actions)", 3)
    if tipo == "prompt":
        add("instruções para IA", 2)
    if '"n8n-nodes-base.webhook"' in texto:
        add("webhook (n8n)", 5)
    return achadas


def detectar_pontos(texto, tipo):
    pontos = []
    total = 0
    for i, linha in enumerate(linhas_de(texto), 1):
        if len(linha) > 2000:
            linha = linha[:2000]
        nomes = []
        if tipo != "prompt":
            for nome, categoria, rx in PONTOS_RX:
                if rx.search(linha):
                    nomes.append((nome, categoria))
        for descricao, _trecho in achar_segredos(linha):
            nomes.append(("possível segredo: " + descricao, "segredo-exposto"))
        if PONTO_INSTRUCAO[2].search(linha):
            nomes.append((PONTO_INSTRUCAO[0], PONTO_INSTRUCAO[1]))
        for nome, categoria in nomes:
            total += 1
            if len(pontos) < MAX_PONTOS_ARQUIVO:
                pontos.append({"linha": i, "nome": nome, "categoria": categoria,
                               "trecho": sem_quebra(mascarar(linha.strip()), 160)})
    return pontos, total


# ---------------------------------------------------------------------------
# Stack e versões
# ---------------------------------------------------------------------------


def versao_do_spec(spec):
    if not isinstance(spec, str):
        return None
    m = re.search(r"(\d+)\.(\d+)\.(\d+)(?:-[0-9A-Za-z.\-]+)?", spec)
    return m.group(0) if m else None


def versao_no_lockfile(raiz, todos, pacote):
    locks = sorted((p for p in todos if p.rsplit("/", 1)[-1].lower() in
                    ("package-lock.json", "npm-shrinkwrap.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock")
                    and not em_pasta_ignorada(p)), key=lambda p: (p.count("/"), p))
    e = re.escape(pacote)
    for p in locks:
        caminho = junta(raiz, p)
        try:
            if os.path.getsize(caminho) > 64 * 1024 * 1024:
                continue
            texto = ler_texto(caminho)
        except OSError:
            continue
        base = p.rsplit("/", 1)[-1].lower()
        v = None
        if base in ("package-lock.json", "npm-shrinkwrap.json"):
            try:
                dados = json.loads(texto)
            except ValueError:
                dados = {}
            info = (dados.get("packages") or {}).get("node_modules/" + pacote) if isinstance(dados, dict) else None
            if isinstance(info, dict):
                v = info.get("version")
            if not v and isinstance(dados, dict):
                dep = (dados.get("dependencies") or {}).get(pacote)
                if isinstance(dep, dict):
                    v = dep.get("version")
        elif base == "pnpm-lock.yaml":
            m = re.search(r"(?m)^\s+'?" + e + r"'?:\s*\n\s+specifier:[^\n]*\n\s+version:\s*'?(\d+\.\d+\.\d+[^\s('\"]*)", texto)
            if not m:
                m = re.search(r"(?m)^\s+'?/?" + e + r"[@/](\d+\.\d+\.\d+[^\s:('\"]*)", texto)
            v = m.group(1) if m else None
        elif base == "yarn.lock":
            m = re.search(r'(?m)^"?' + e + r'@[^\n]*:\s*\n\s+version:?\s+"?(\d+\.\d+\.\d+[^"\s]*)', texto)
            v = m.group(1) if m else None
        elif base == "bun.lock":
            m = re.search(r'"' + e + r'":\s*\[\s*"' + e + r'@(\d+\.\d+\.\d+[^"]*)"', texto)
            v = m.group(1) if m else None
        if isinstance(v, str) and tupla(v):
            return v
    return None


def detectar_stack(raiz, todos):
    conjunto = set(todos)
    deps = {}
    pacotes = sorted((p for p in todos if p.rsplit("/", 1)[-1] == "package.json" and not em_pasta_ignorada(p)),
                     key=lambda p: (p.count("/"), p))
    for p in pacotes:
        dados = ler_json_seguro(junta(raiz, p))
        if isinstance(dados, dict):
            for chave in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
                bloco = dados.get(chave)
                if isinstance(bloco, dict):
                    for k, v in bloco.items():
                        if isinstance(v, str):
                            deps.setdefault(k, v)
    python = ""
    for p in todos:
        base = p.rsplit("/", 1)[-1].lower()
        if em_pasta_ignorada(p):
            continue
        if (base.startswith("requirements") and base.endswith(".txt")) or base in ("pyproject.toml", "pipfile", "setup.py", "setup.cfg"):
            try:
                python += ler_texto(junta(raiz, p), 256 * 1024).lower() + "\n"
            except OSError:
                pass
    compositor = {}
    if "composer.json" in conjunto:
        dados = ler_json_seguro(junta(raiz, "composer.json"))
        if isinstance(dados, dict):
            compositor = dados.get("require") or {}
    gemfile = ""
    if "Gemfile" in conjunto:
        try:
            gemfile = ler_texto(junta(raiz, "Gemfile"), 128 * 1024).lower()
        except OSError:
            pass

    versoes, fontes = {}, {}
    for pacote in ("next", "react", "react-server-dom-webpack", "react-server-dom-parcel", "react-server-dom-turbopack"):
        v = versao_no_lockfile(raiz, todos, pacote) if pacote in deps or pacote.startswith("react-server") else None
        if v:
            versoes[pacote], fontes[pacote] = v, "lockfile"
        elif pacote in deps and versao_do_spec(deps[pacote]):
            versoes[pacote], fontes[pacote] = versao_do_spec(deps[pacote]), "package.json"
        elif pacote in deps:
            versoes[pacote], fontes[pacote] = deps[pacote], "package.json"

    stack = []

    def tem(*nomes):
        return any(n in deps for n in nomes)

    def tem_prefixo(prefixo):
        return any(k.startswith(prefixo) for k in deps)

    def tem_arquivo(rx):
        r = re.compile(rx, re.I)
        return any(r.search(p) for p in todos)

    def add(rotulo):
        if rotulo not in stack:
            stack.append(rotulo)

    if tem("next"):
        add("Next.js " + versoes["next"] if "next" in versoes else "Next.js")
    if tem_prefixo("@remix-run/") or tem("react-router", "@react-router/dev"):
        add("Remix / React Router")
    if tem("nuxt"):
        add("Nuxt")
    elif tem("vue"):
        add("Vue")
    if tem("@sveltejs/kit"):
        add("SvelteKit")
    elif tem("svelte"):
        add("Svelte")
    if tem("astro"):
        add("Astro")
    if tem("expo"):
        add("Expo")
    elif tem("react-native"):
        add("React Native")
    if tem("react") and not tem("next", "expo", "react-native"):
        add("React " + versoes["react"] if "react" in versoes else "React")
    if tem("vite"):
        add("Vite")
    if tem("electron"):
        add("Electron")
    for pacote, rotulo in (("express", "Express"), ("fastify", "Fastify"), ("hono", "Hono"), ("koa", "Koa"),
                           ("@nestjs/core", "NestJS")):
        if tem(pacote):
            add(rotulo)
    if tem_prefixo("@supabase/") or tem_arquivo(r"(^|/)supabase/(config\.toml|migrations/|functions/)"):
        add("Supabase")
    if tem("firebase", "firebase-admin", "firebase-functions") or tem_arquivo(r"(^|/)(firebase\.json|firestore\.rules|storage\.rules)$"):
        add("Firebase")
    if tem("prisma", "@prisma/client"):
        add("Prisma")
    if tem("drizzle-orm"):
        add("Drizzle")
    if tem("mongoose", "mongodb"):
        add("MongoDB")
    if tem("pg", "postgres", "@neondatabase/serverless", "@vercel/postgres"):
        add("Postgres direto")
    if tem("mysql", "mysql2"):
        add("MySQL")
    if tem("stripe", "@stripe/stripe-js"):
        add("Stripe")
    if tem("mercadopago"):
        add("Mercado Pago")
    if tem("openai") or "openai" in python:
        add("IA: OpenAI")
    if tem("@anthropic-ai/sdk") or "anthropic" in python:
        add("IA: Anthropic")
    if tem("ai") or tem_prefixo("@ai-sdk/"):
        add("IA: Vercel AI SDK")
    if tem("langchain") or tem_prefixo("@langchain/") or "langchain" in python:
        add("IA: LangChain")
    if tem("@google/generative-ai", "@google/genai") or "google-generativeai" in python or "google-genai" in python:
        add("IA: Google Gemini")
    if tem_prefixo("@modelcontextprotocol/") or re.search(r"^mcp\b", python, re.M):
        add("MCP")
    if python:
        add("Python")
        for chave, rotulo in (("django", "Django"), ("flask", "Flask"), ("fastapi", "FastAPI"), ("sqlalchemy", "SQLAlchemy")):
            if re.search(r"(^|[\s\"'])" + chave + r"\b", python, re.M):
                add(rotulo)
    if compositor or tem_arquivo(r"\.php$"):
        add("PHP")
        if "laravel/framework" in compositor:
            add("Laravel")
    if tem_arquivo(r"(^|/)wp-(config|content|includes)"):
        add("WordPress")
    if gemfile:
        add("Ruby on Rails" if "rails" in gemfile else "Ruby")
    if "go.mod" in conjunto:
        add("Go")
    if "Cargo.toml" in conjunto:
        add("Rust")
    if tem("lovable-tagger"):
        add("Lovable")
    if tem_arquivo(r"^\.bolt/"):
        add("Bolt")
    if "vercel.json" in conjunto or tem("@vercel/analytics", "@vercel/postgres", "@vercel/kv", "@vercel/blob"):
        add("Vercel")
    if "netlify.toml" in conjunto:
        add("Netlify")
    if tem_arquivo(r"(^|/)(dockerfile[^/]*|docker-compose[^/]*\.ya?ml|compose\.ya?ml)$"):
        add("Docker")
    if tem_arquivo(r"^\.github/workflows/"):
        add("GitHub Actions")
    return stack, versoes, fontes, deps


def secoes_de_stack(stack, sinais):
    nomes = " ".join(stack).lower()
    secoes = []

    def add(s):
        if s not in secoes:
            secoes.append(s)

    if "next.js" in nomes:
        add("Next.js")
    if "supabase" in nomes:
        add("Supabase")
    if "vercel" in nomes or "next.js" in nomes:
        add("Vercel")
    if any(x in nomes for x in ("express", "fastify", "hono", "koa", "nestjs", "prisma", "drizzle", "mongodb", "postgres direto", "mysql")):
        add("Node e Express")
    if "postgres direto" in nomes or "mysql" in nomes:
        add("Banco com SQL direto (pg, mysql2)")
    if "python" in nomes:
        add("Python (Flask, Django, FastAPI)")
    if "firebase" in nomes:
        add("Firebase")
    if "lovable" in nomes or "bolt" in nomes or ("vite" in nomes and "supabase" in nomes):
        add("Lovable, Bolt, v0 e apps Vite com Supabase")
    if "expo" in nomes or "react native" in nomes:
        add("Expo e React Native")
    if "n8n" in sinais:
        add("n8n, Make e automações")
    if "whatsapp" in sinais:
        add("WhatsApp")
    if "pagamento" in sinais or "stripe" in nomes or "mercado pago" in nomes:
        add("Pagamentos (Stripe, Mercado Pago, Asaas, Pix)")
    if "github actions" in nomes:
        add("GitHub Actions")
    if "docker" in nomes:
        add("Docker e VPS")
    if "php" in nomes or "wordpress" in nomes:
        add("PHP e WordPress")
    return secoes


# ---------------------------------------------------------------------------
# Alertas automáticos
# ---------------------------------------------------------------------------


def alertas_next(versao, fonte, tem_middleware, tem_app_router):
    alertas = []
    t = tupla(versao)
    if not t:
        return [("info", "Não deu para saber a versão do Next.js ({}). Confira no lockfile.".format(versao))]
    nota = "" if fonte == "lockfile" else " (versão do package.json; sem lockfile, a instalada pode ser outra)"
    if tem_middleware:
        maior = t[0]
        afetada = maior <= 11 or (maior in CORRECAO_29927 and t < CORRECAO_29927[maior])
        if afetada:
            alvo = fmt_versao(CORRECAO_29927.get(maior, (12, 3, 5)))
            alertas.append(("alto", "Next.js {}{} com middleware: versão afetada pela CVE-2025-29927, que deixa pular o "
                                    "middleware com um cabeçalho. Se ele é a única trava de alguma área, é grave. Corrigido "
                                    "a partir de {} nessa linha.".format(versao, nota, alvo)))
    if tem_app_router:
        linha = t[:2]
        if linha in CORRECAO_55182 and t < CORRECAO_55182[linha]:
            alertas.append(("critico", "Next.js {}{} com App Router: versão afetada pela CVE-2025-55182 (execução de "
                                       "código no servidor pelos React Server Components). Atualize para {} ou mais novo "
                                       "e confira o aviso oficial.".format(versao, nota, fmt_versao(CORRECAO_RSC_SEGUINTES[linha]))))
        elif linha in CORRECAO_RSC_SEGUINTES and t < CORRECAO_RSC_SEGUINTES[linha]:
            alertas.append(("medio", "Next.js {}{} com App Router: há correções posteriores do React Server Components "
                                     "(negação de serviço e outras). Atualize para {} ou mais novo e confira o aviso "
                                     "oficial.".format(versao, nota, fmt_versao(CORRECAO_RSC_SEGUINTES[linha]))))
    if "canary" in versao:
        alertas.append(("info", "Next.js em versão canary ({}): confira os avisos de segurança dessa linha.".format(versao)))
    return alertas


def nomes_de_variaveis(caminho):
    nomes = []
    try:
        texto = ler_texto(caminho, 256 * 1024)
    except OSError:
        return nomes
    for linha in linhas_de(texto):
        m = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=", linha)
        if m and m.group(1) not in nomes:
            nomes.append(m.group(1))
    return nomes


RX_PUBLICA_BUSCA = re.compile(
    r"\b((?:NEXT_PUBLIC|VITE|EXPO_PUBLIC|REACT_APP|NUXT_PUBLIC|PUBLIC|GATSBY)_[A-Z0-9_]*"
    r"(?:SECRET|SERVICE_?ROLE|PRIVATE|PASSWORD|SENHA|TOKEN|ADMIN|ACCESS_KEY)[A-Z0-9_]*)")
RX_PUBLICA_GRAVE = re.compile(r"SECRET|SERVICE_?ROLE|PRIVATE|PASSWORD|SENHA")


def alertas_env(raiz, todos, fonte, rastreados, publicas_codigo=None):
    """Alertas de arquivos .env (só nomes de variáveis; valores nunca são lidos para o relatório)."""
    alertas = []
    publicas = {}
    for c in todos:
        if not RX_ENV.search(c) or em_pasta_ignorada(c):
            continue
        caminho = junta(raiz, c)
        if not os.path.isfile(caminho) or os.path.islink(caminho):
            continue
        nomes = nomes_de_variaveis(caminho)
        if eh_env_real(c):
            lista = ", ".join(nomes[:12]) + (" e mais {}".format(len(nomes) - 12) if len(nomes) > 12 else "")
            if fonte == "git" and rastreados is not None and c in rastreados:
                alertas.append(("alto", "O arquivo {} está no git{}. Quem tem acesso ao repositório vê os valores: tire do git, "
                                        "coloque no .gitignore e troque as chaves.".format(c, " (variáveis: " + lista + ")" if nomes else "")))
            elif fonte == "git":
                alertas.append(("medio", "O arquivo {} não está no .gitignore: pode ir para o git no próximo commit.".format(c)))
        for n in nomes:
            m = RX_PUBLICA_BUSCA.match(n)
            if m and m.group(1) == n:
                publicas.setdefault(n, set()).add(c)
    for n, arquivos in (publicas_codigo or {}).items():
        publicas.setdefault(n, set()).update(arquivos)
    graves = sorted(n for n in publicas if RX_PUBLICA_GRAVE.search(n))
    leves = sorted(n for n in publicas if n not in graves)

    def lista_de(nomes):
        return "; ".join("{} ({})".format(n, ", ".join(sorted(publicas[n])[:4])) for n in nomes[:8])

    if graves:
        alertas.append(("alto", "Variável pública com nome de segredo: {}. Tudo com prefixo público (NEXT_PUBLIC_, VITE_…) "
                                "vai para o navegador de qualquer visitante; se for chave de verdade, troque a chave.".format(lista_de(graves))))
    if leves:
        alertas.append(("medio", "Variável pública com nome de token: {}. Vai para o navegador; confira se é um token "
                                 "público por desenho (como o de mapas) ou um segredo.".format(lista_de(leves))))
    return alertas


RX_TABELA = r'((?:"?[\w$]+"?\s*\.\s*)?"?[\w$]+"?)'
RX_CRIA_TABELA = re.compile(r"(?i)\bcreate\s+(?:unlogged\s+)?table\s+(?:if\s+not\s+exists\s+)?" + RX_TABELA)
RX_APAGA_TABELA = re.compile(r"(?i)\bdrop\s+table\s+(?:if\s+exists\s+)?" + RX_TABELA)
RX_LIGA_RLS = re.compile(r"(?i)\balter\s+table\s+(?:if\s+exists\s+)?(?:only\s+)?" + RX_TABELA + r"\s+enable\s+row\s+level\s+security")
RX_DESLIGA_RLS = re.compile(r"(?i)\balter\s+table\s+(?:if\s+exists\s+)?(?:only\s+)?" + RX_TABELA + r"\s+disable\s+row\s+level\s+security")
RX_POLICY = re.compile(r'(?is)\bcreate\s+policy\s+("(?:[^"]|"")+"|[\w$]+)\s+on\s+' + RX_TABELA + r"(.*?);")


def _nome_tabela(bruto):
    nome = re.sub(r'["\s]', "", bruto or "").lower()
    if not nome:
        return ""
    return nome if "." in nome else "public." + nome


def _sem_comentarios_sql(texto):
    texto = re.sub(r"/\*.*?\*/", " ", texto, flags=re.S)
    return re.sub(r"--[^\n]*", "", texto)


def alertas_banco(raiz, todos):
    sqls = sorted(p for p in todos if p.lower().endswith(".sql") and not em_pasta_ignorada(p) and not eh_teste(p))
    criadas, com_rls, abertas = {}, set(), []
    for p in sqls:
        try:
            caminho = junta(raiz, p)
            if os.path.getsize(caminho) > 4 * 1024 * 1024:
                continue
            texto = _sem_comentarios_sql(ler_texto(caminho))
        except OSError:
            continue
        eventos = []
        for rx, tipo in ((RX_CRIA_TABELA, "cria"), (RX_APAGA_TABELA, "apaga"), (RX_LIGA_RLS, "liga"), (RX_DESLIGA_RLS, "desliga")):
            for m in rx.finditer(texto):
                eventos.append((m.start(), tipo, _nome_tabela(m.group(1))))
        for _pos, tipo, nome in sorted(eventos):
            if tipo == "cria":
                criadas.setdefault(nome, p)
            elif tipo == "apaga":
                criadas.pop(nome, None)
                com_rls.discard(nome)
            elif tipo == "liga":
                com_rls.add(nome)
            else:
                com_rls.discard(nome)
        for m in RX_POLICY.finditer(texto):
            corpo = m.group(3)
            if re.search(r"(?i)using\s*\(\s*true\s*\)|with\s+check\s*\(\s*true\s*\)", corpo):
                op = re.search(r"(?i)\bfor\s+(select|insert|update|delete|all)\b", corpo)
                papeis = re.search(r"(?i)\bto\s+([\w\s,]+?)(?=\s+using\b|\s+with\b|$)", corpo.strip())
                abertas.append((_nome_tabela(m.group(2)), m.group(1).strip('"'), (op.group(1).lower() if op else "all"),
                                (re.sub(r"\s+", " ", papeis.group(1)).strip() if papeis else "public"), p))
    alertas = []
    sem_rls = [(t, arq) for t, arq in criadas.items() if t.startswith("public.") and t not in com_rls]
    if sem_rls:
        lista = ", ".join("{} ({})".format(t, arq) for t, arq in sorted(sem_rls)[:15])
        alertas.append(("alto", "Tabelas criadas sem RLS em nenhuma migration: {}. Sem RLS, quem tem a chave pública lê "
                                "e altera tudo. Confira também no painel do Supabase.".format(lista)))
    for tabela, nome, op, papeis, arq in abertas[:15]:
        if op == "select":
            alertas.append(("info", "Leitura aberta: \"{}\" em {} (select, para {}) em {}. É normal para dado público, "
                                    "como vitrine; confira se a tabela não guarda dado pessoal.".format(nome, tabela, papeis, arq)))
        else:
            alertas.append(("medio", "Policy que libera geral: \"{}\" em {} ({}, para {}) em {}. Qualquer um com acesso "
                                     "grava sem checagem; confira se é de propósito.".format(nome, tabela, op, papeis, arq)))
    return alertas


def alertas_react(versoes):
    alertas = []
    for pacote in ("react-server-dom-webpack", "react-server-dom-parcel", "react-server-dom-turbopack"):
        t = tupla(versoes.get(pacote, ""))
        if t and t in RSC_AFETADOS:
            alertas.append(("critico", "{} {}: versão afetada pela CVE-2025-55182 (execução de código no servidor). "
                                       "Atualize para a versão corrigida mais nova da linha 19.x.".format(pacote, versoes[pacote])))
    return alertas


# ---------------------------------------------------------------------------
# Diff
# ---------------------------------------------------------------------------

RX_TRAVA_REMOVIDA = re.compile(
    r"(?i)getUser|getSession|getClaims|requireAuth|requireAdmin|isAdmin|role|verify|signature|assinatura"
    r"|row level security|policy|permission|permiss|csrf|ratelimit|rate_limit|auth\(|authorize|checar|conferir")


def info_diff(raiz, base):
    if rodar_git(raiz, "rev-parse", "--is-inside-work-tree") is None:
        raise Erro("o modo diff precisa de um repositório git")
    if rodar_git(raiz, "rev-parse", "--verify", "--quiet", "HEAD") is None:
        raise Erro("o repositório ainda não tem commits; use o modo completo (mapa)")
    candidatas = [base] if base else ["main", "master", "origin/main", "origin/master", "develop"]
    escolhida = None
    for b in candidatas:
        if rodar_git(raiz, "rev-parse", "--verify", "--quiet", b + "^{commit}") is not None:
            escolhida = b
            break
    if not escolhida:
        raise Erro("não achei a branch base ({}); diga qual é com --base".format(", ".join(candidatas)))
    mb = (rodar_git(raiz, "merge-base", "HEAD", escolhida) or "").strip()
    if not mb:
        raise Erro("não achei um ponto em comum entre HEAD e {}".format(escolhida))
    status = rodar_git(raiz, "diff", "--no-ext-diff", "--no-textconv", "--relative", "--name-status", "-M", "-z", mb)
    if status is None:
        raise Erro("o git diff falhou")
    campos = [c for c in status.split("\0")]
    alterados, removidos, renomeados = [], [], {}
    i = 0
    while i < len(campos):
        codigo = campos[i]
        if not codigo:
            i += 1
            continue
        letra = codigo[0]
        if letra in "RC":
            antigo, novo = caminho_posix(campos[i + 1]), caminho_posix(campos[i + 2])
            alterados.append(novo)
            renomeados[novo] = antigo
            i += 3
        else:
            caminho = caminho_posix(campos[i + 1]) if i + 1 < len(campos) else ""
            if letra == "D":
                removidos.append(caminho)
            elif caminho:
                alterados.append(caminho)
            i += 2
    novos = [caminho_posix(p) for p in (rodar_git(raiz, "ls-files", "-z", "--others", "--exclude-standard") or "").split("\0") if p]
    mudancas, travas = {}, []
    texto_diff = rodar_git(raiz, "diff", "--no-ext-diff", "--no-textconv", "--relative", "--no-color", "-U0", "-M", mb) or ""
    atual, antigo_atual, linha_antiga = None, None, 0
    for linha in texto_diff.split("\n"):
        if linha.startswith("--- "):
            antigo_atual = caminho_posix(linha[6:]) if linha.startswith("--- a/") else None
            continue
        if linha.startswith("+++ "):
            atual = caminho_posix(linha[6:]) if linha.startswith("+++ b/") else None
            continue
        m = re.match(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", linha)
        if m:
            linha_antiga = int(m.group(1))
            ini, qtd = int(m.group(3)), int(m.group(4)) if m.group(4) is not None else 1
            if atual:
                mudancas.setdefault(atual, []).append([ini, ini + max(qtd, 1) - 1] if qtd else [max(ini, 1), max(ini, 1)])
            continue
        if linha.startswith("-") and not linha.startswith("---"):
            if RX_TRAVA_REMOVIDA.search(linha):
                travas.append((atual or antigo_atual or "?", linha_antiga, sem_quebra(mascarar(linha[1:].strip()), 120)))
            linha_antiga += 1
    for p in novos:
        mudancas[p] = "arquivo novo"
    todos_alterados = sorted(set(a for a in alterados + novos if os.path.isfile(junta(raiz, a))))
    return {"base": escolhida, "merge_base": mb, "arquivos": todos_alterados, "removidos": sorted(set(removidos)),
            "renomeados": renomeados, "mudancas": mudancas, "travas_removidas": travas}


def alertas_diff(raiz, info):
    alertas = []
    deps = [p for p in info["arquivos"] + info["removidos"] if p.rsplit("/", 1)[-1].lower() in NOMES_DEPENDENCIAS]
    if deps:
        detalhe = ""
        for p in deps:
            if p.rsplit("/", 1)[-1] != "package.json":
                continue
            antes_txt = rodar_git(raiz, "show", "{}:./{}".format(info["merge_base"], p))
            try:
                antes = json.loads(antes_txt) if antes_txt else {}
            except ValueError:
                antes = {}
            depois = ler_json_seguro(junta(raiz, p)) or {}
            novos, mudaram, saiu = [], [], []
            for chave in ("dependencies", "devDependencies"):
                a = antes.get(chave) or {} if isinstance(antes, dict) else {}
                d = depois.get(chave) or {} if isinstance(depois, dict) else {}
                for k, v in d.items():
                    if k not in a:
                        novos.append("{}@{}".format(k, v))
                    elif a[k] != v:
                        mudaram.append("{} {} → {}".format(k, a[k], v))
                saiu += [k for k in a if k not in d]
            partes = []
            if novos:
                partes.append("novos: " + ", ".join(novos[:10]))
            if mudaram:
                partes.append("mudaram: " + ", ".join(mudaram[:10]))
            if saiu:
                partes.append("saíram: " + ", ".join(saiu[:10]))
            if partes:
                detalhe += " Em {}: {}.".format(p, "; ".join(partes))
        alertas.append(("medio", "As dependências mudaram ({}).{} Confira pacotes novos (nome parecido com um conhecido, "
                                 "pouca gente usando, script de instalação).".format(", ".join(deps), detalhe)))
    if info["removidos"]:
        sensiveis = [p for p in info["removidos"] if RX_CAMINHO_SENSIVEL.search(p)]
        alertas.append(("alto" if sensiveis else "info",
                        "Arquivos apagados: {}. Confira se alguma proteção saiu junto.".format(", ".join(info["removidos"][:20]))))
    if info["travas_removidas"]:
        exemplos = "; ".join("{}:{} `{}`".format(a, l, t) for a, l, t in info["travas_removidas"][:6])
        alertas.append(("medio", "Linhas removidas que parecem checagem ou trava ({}): {}. Confira se a proteção continua "
                                 "em outro lugar.".format(len(info["travas_removidas"]), exemplos)))
    return alertas


# ---------------------------------------------------------------------------
# Mapa (completa, rápida e diff)
# ---------------------------------------------------------------------------


def eh_config_importante(caminho):
    c = caminho.lower()
    nome = c.rsplit("/", 1)[-1]
    return bool(re.match(r"next\.config\.|vercel\.json$|netlify\.toml$|firebase\.json$|firestore\.rules$|storage\.rules$"
                         r"|dockerfile|docker-compose|compose\.ya?ml$|nginx\.conf$|\.env\.|package\.json$", nome)
                or c.startswith(".github/workflows/") or c.endswith("supabase/config.toml"))


def montar_lotes(arquivos, max_arquivos, max_linhas):
    def chave_pasta(caminho):
        partes = caminho.split("/")
        if len(partes) >= 3:
            return partes[0] + "/" + partes[1]
        return partes[0] if len(partes) == 2 else ""

    grupos, atual, linhas, chave_atual = [], [], 0, None
    # Arquivos da raiz (configuração, middleware, package.json) primeiro, juntos; depois as pastas.
    for a in sorted(arquivos, key=lambda x: ("/" in x["caminho"], x["caminho"])):
        if a["linhas"] > max_linhas:
            if atual:
                grupos.append(atual)
            grupos.append([a])
            atual, linhas, chave_atual = [], 0, None
            continue
        chave = chave_pasta(a["caminho"])
        cheio = len(atual) >= max_arquivos or linhas + a["linhas"] > max_linhas
        trocou = (chave_atual is not None and chave != chave_atual
                  and (len(atual) >= 0.6 * max_arquivos or linhas >= 0.6 * max_linhas))
        if atual and (cheio or trocou):
            grupos.append(atual)
            atual, linhas = [], 0
        atual.append(a)
        linhas += a["linhas"]
        chave_atual = chave
    if atual:
        grupos.append(atual)
    grupos.sort(key=lambda g: (-max(x["pontuacao"] for x in g), -sum(x["pontuacao"] for x in g), g[0]["caminho"]))
    largura = max(2, len(str(len(grupos))))
    lotes = []
    for i, g in enumerate(grupos, 1):
        nome = "lote-" + str(i).zfill(largura)
        for a in g:
            a["lote"] = nome
        lotes.append({"nome": nome, "arquivos": [a["caminho"] for a in g], "linhas": sum(a["linhas"] for a in g),
                      "pontuacao": max(a["pontuacao"] for a in g)})
    return lotes


def analisar(raiz, args, diff=None):
    todos, fonte, rastreados, pastas_ignoradas = listar_arquivos(raiz)
    stack, versoes, fontes_versao, deps = detectar_stack(raiz, todos)
    tem_next = "next" in deps
    candidatos = diff["arquivos"] if diff else todos
    incluidos, pulados = [], [{"caminho": p, "motivo": "pasta de dependências, build ou ferramenta"}
                              for p in pastas_ignoradas if p.strip("/") != PASTA]
    sinais = set()
    publicas_codigo = {}
    max_bytes = int(args.max_kb * 1024)
    for c in candidatos:
        caminho = junta(raiz, c)
        if os.path.islink(caminho):
            pulados.append({"caminho": c, "motivo": "link simbólico"})
            continue
        if os.path.isdir(caminho):
            pulados.append({"caminho": c, "motivo": "submódulo ou pasta"})
            continue
        if not os.path.isfile(caminho):
            continue
        tipo, motivo = classificar(c, args.com_testes)
        if not tipo:
            pulados.append({"caminho": c, "motivo": motivo})
            continue
        tamanho = os.path.getsize(caminho)
        if tamanho > max_bytes:
            pulados.append({"caminho": c, "motivo": "grande demais ({} KB; limite {} KB)".format(tamanho // 1024, int(args.max_kb))})
            continue
        try:
            with open(caminho, "rb") as f:
                bruto = f.read()
        except OSError as e:
            pulados.append({"caminho": c, "motivo": "não deu para ler ({})".format(e.__class__.__name__)})
            continue
        if b"\0" in bruto[:8192]:
            pulados.append({"caminho": c, "motivo": "binário"})
            continue
        texto = bruto.decode("utf-8", errors="replace")
        linhas = linhas_de(texto)
        if tipo != "prompt" and RX_GERADO.search(texto[:1500]):
            pulados.append({"caminho": c, "motivo": "arquivo gerado automaticamente"})
            continue
        if len(texto) > 5000 and (len(linhas) <= 3 or len(texto) / max(1, len(linhas)) > 500):
            pulados.append({"caminho": c, "motivo": "minificado ou gerado (linhas muito longas)"})
            continue
        entradas = detectar_entradas(c, texto, tipo, tem_next)
        pontos, total_pontos = detectar_pontos(texto, tipo)
        if tipo in ("codigo", "config"):
            for m in RX_PUBLICA_BUSCA.finditer(texto):
                publicas_codigo.setdefault(m.group(1), set()).add(c)
        for p in pontos:
            if p["nome"] == "pagamento":
                sinais.add("pagamento")
            if p["nome"].startswith("mensagens") and "whatsapp" in p["trecho"].lower():
                sinais.add("whatsapp")
        if '"n8n-nodes-base.' in texto:
            sinais.add("n8n")
        distintos = len(set(p["nome"] for p in pontos))
        pontuacao = (max([e[1] for e in entradas] or [0]) + min(8, 2 * distintos)
                     + {"sql": 3, "config": 1, "prompt": 2}.get(tipo, 0)
                     + (2 if RX_CAMINHO_SENSIVEL.search(c) else 0))
        registro = {"caminho": c, "tipo": tipo, "linhas": len(linhas), "kb": round(tamanho / 1024.0, 1),
                    "pontuacao": pontuacao, "entradas": [e[0] for e in entradas], "pontos": pontos,
                    "total_pontos": total_pontos, "lote": None}
        if diff:
            registro["mudancas"] = diff["mudancas"].get(c, [])
            if c in diff["renomeados"]:
                registro["renomeado_de"] = diff["renomeados"][c]
        incluidos.append(registro)
    if "n8n" in sinais:
        stack.append("n8n")
    fora_rapida = []
    if getattr(args, "rapida", False):
        prioridade = [a for a in incluidos if a["entradas"] or a["pontos"] or a["tipo"] == "sql" or eh_config_importante(a["caminho"])]
        prioridade.sort(key=lambda a: (-a["pontuacao"], a["caminho"]))
        escolhidos = prioridade[:LIMITE_RAPIDA]
        nomes = set(a["caminho"] for a in escolhidos)
        fora_rapida = sorted(a["caminho"] for a in incluidos if a["caminho"] not in nomes)
        incluidos = escolhidos

    alertas = []
    if tem_next and "next" in versoes:
        tem_middleware = any(re.match(r"^(src/)?middleware\.[cm]?[jt]s$", p, re.I) for p in todos)
        tem_app = any(re.search(r"^(src/)?app/(.+/)?(page|layout|route)\.[cm]?[jt]sx?$", p, re.I) for p in todos)
        alertas += alertas_next(versoes["next"], fontes_versao.get("next"), tem_middleware, tem_app)
    alertas += alertas_react(versoes)
    alertas += alertas_env(raiz, todos, fonte, rastreados, publicas_codigo)
    if "Supabase" in stack or any(p.lower().endswith(".sql") for p in todos):
        alertas += alertas_banco(raiz, todos)
    if diff:
        alertas += alertas_diff(raiz, diff)
    ordem = {"critico": 0, "alto": 1, "medio": 2, "info": 3}
    alertas.sort(key=lambda a: ordem.get(a[0], 9))
    return {
        "todos": todos, "fonte": fonte, "stack": stack, "versoes": versoes, "sinais": sorted(sinais),
        "incluidos": incluidos, "pulados": pulados, "fora_rapida": fora_rapida,
        "alertas": [{"nivel": n, "texto": t} for n, t in alertas],
    }


def escrever_lotes(saida, lotes, por_caminho, modo, diff):
    for lote in lotes:
        cab = ["# ICS · {} · {} arquivo(s) · {} linhas · modo {}".format(
            lote["nome"], len(lote["arquivos"]), numero(lote["linhas"]), modo),
            "# Leia cada arquivo inteiro e grave .ics/achados/{}.json (formato em references/formato.md).".format(lote["nome"]),
            "# Pistas deste lote (portas de entrada e pontos quentes) estão em .ics/superficie.md."]
        if diff:
            for c in lote["arquivos"]:
                mud = por_caminho[c].get("mudancas")
                if mud == "arquivo novo":
                    cab.append("# mudou: {} (arquivo novo)".format(c))
                elif mud:
                    faixas = ", ".join(str(a) if a == b else "{}-{}".format(a, b) for a, b in mud[:30])
                    cab.append("# mudou: {} (linhas {})".format(c, faixas))
        saida.escrever("lotes/{}.txt".format(lote["nome"]), "\n".join(cab + lote["arquivos"]) + "\n")


def texto_superficie(mapa, por_caminho):
    modo_txt = {"completa": "revisão completa", "rapida": "revisão rápida (só o essencial)",
                "diff": "revisão do que mudou desde {}".format(mapa.get("base", ""))}[mapa["modo"]]
    linhas = ["# Superfície · {}".format(mapa["projeto"]), "",
              "Gerado pela IPD Code Security {} em {} · {}.".format(VERSAO, mapa["criado_em_texto"], modo_txt),
              "Pontos quentes e alertas são pistas para a revisão, não achados prontos.", "", "## Números", ""]
    n_incl = len(mapa["arquivos"])
    linhas.append("- Arquivos no projeto: {} (lista {})".format(numero(mapa["total_listados"]),
                                                                  "do git" if mapa["fonte_lista"] == "git" else "da pasta"))
    linhas.append("- Para revisar: {} arquivos, {} linhas, {} lote(s)".format(
        numero(n_incl), numero(sum(a["linhas"] for a in mapa["arquivos"])), len(mapa["lotes"])))
    linhas.append("- Fora da revisão: {} (motivos no fim)".format(numero(len(mapa["pulados"]))))
    if mapa["modo"] == "rapida":
        linhas.append("- Ficaram fora da revisão rápida: {} arquivos de código".format(numero(len(mapa["fora_rapida"]))))
    if mapa["modo"] == "diff":
        linhas.append("- Arquivos apagados desde a base: {}".format(numero(len(mapa.get("removidos", [])))))
    linhas += ["", "## Stack", ""]
    linhas.append("- " + (", ".join(mapa["stack"]) if mapa["stack"] else "não identificada"))
    if mapa["secoes_stacks"]:
        linhas.append("- Leia em `references/stacks.md`: " + "; ".join(mapa["secoes_stacks"]))
    if any(s.startswith("IA:") or s == "MCP" for s in mapa["stack"]) or any(
            p["nome"] == "chamada de IA" for a in mapa["arquivos"] for p in a["pontos"]):
        linhas.append("- O projeto usa IA: leia também `references/ia-e-agentes.md`")
    linhas += ["", "## Alertas", ""]
    if mapa["alertas"]:
        for a in mapa["alertas"]:
            linhas.append("- **{}** · {}".format(ROTULO_ALERTA.get(a["nivel"], a["nivel"]), a["texto"]))
    else:
        linhas.append("- Nenhum alerta automático.")
    linhas += ["", "## Portas de entrada", ""]
    entradas = [a for a in mapa["arquivos"] if a["entradas"]]
    if entradas:
        linhas += ["| Arquivo | Tipo | Lote |", "|---|---|---|"]
        for a in sorted(entradas, key=lambda x: (-x["pontuacao"], x["caminho"])):
            linhas.append("| `{}` | {} | {} |".format(a["caminho"], ", ".join(a["entradas"]), a["lote"]))
    else:
        linhas.append("- Nenhuma porta de entrada reconhecida automaticamente. Procure na leitura.")
    linhas += ["", "## Pontos quentes", ""]
    total = 0
    for a in sorted(mapa["arquivos"], key=lambda x: (-x["pontuacao"], x["caminho"])):
        for p in a["pontos"]:
            total += 1
            if total <= 250:
                linhas.append("- `{}:{}` · {} · `{}`".format(a["caminho"], p["linha"], p["nome"], p["trecho"].replace("`", "'")))
    if total == 0:
        linhas.append("- Nenhum ponto quente.")
    elif total > 250:
        linhas.append("- … e mais {} em `.ics/mapa.json`.".format(numero(total - 250)))
    linhas += ["", "## Lotes", "", "| Lote | Arquivos | Linhas | Destaques |", "|---|---|---|---|"]
    for lote in mapa["lotes"]:
        destaques = sorted((por_caminho[c] for c in lote["arquivos"]), key=lambda x: -x["pontuacao"])[:3]
        linhas.append("| {} | {} | {} | {} |".format(lote["nome"], len(lote["arquivos"]), numero(lote["linhas"]),
                                                    ", ".join("`{}`".format(d["caminho"]) for d in destaques)))
    linhas += ["", "## Fora da revisão", ""]
    grupos = {}
    for p in mapa["pulados"]:
        motivo = re.sub(r" \(\d+ KB; limite \d+ KB\)", " (acima do limite)", p["motivo"])
        motivo = re.sub(r" \(.+\)$", "", motivo) if motivo.startswith("pasta de dependências") else motivo
        grupos.setdefault(motivo, []).append(p["caminho"])
    if grupos:
        linhas += ["| Motivo | Quantos | Exemplos |", "|---|---|---|"]
        for motivo, lista in sorted(grupos.items(), key=lambda x: -len(x[1])):
            linhas.append("| {} | {} | {} |".format(motivo, numero(len(lista)), ", ".join("`{}`".format(x) for x in lista[:3])))
    else:
        linhas.append("- Nada ficou de fora.")
    if mapa["modo"] == "rapida" and mapa["fora_rapida"]:
        linhas += ["", "Fora da revisão rápida (código que não foi lido): " + ", ".join(
            "`{}`".format(x) for x in mapa["fora_rapida"][:40]) + (" …" if len(mapa["fora_rapida"]) > 40 else "")]
    if mapa["modo"] == "diff" and mapa.get("removidos"):
        linhas += ["", "Apagados desde a base: " + ", ".join("`{}`".format(x) for x in mapa["removidos"][:40])]
    return "\n".join(linhas) + "\n"


def preparar_revisao(args, modo):
    raiz = os.path.abspath(args.raiz)
    if not os.path.isdir(raiz):
        raise Erro("pasta não encontrada: " + args.raiz)
    diff = info_diff(raiz, args.base) if modo == "diff" else None
    if diff is not None and not diff["arquivos"] and not diff["removidos"]:
        print("ICS · nada mudou em relação a {}. Nenhum arquivo para revisar.".format(diff["base"]))
        return 0
    if args.lote_arquivos < 1 or args.lote_linhas < 50:
        raise Erro("--lote-arquivos precisa ser 1 ou mais e --lote-linhas 50 ou mais")
    analise = analisar(raiz, args, diff)
    lotes = montar_lotes(analise["incluidos"], args.lote_arquivos, args.lote_linhas)
    saida = Saida(raiz)
    arquivado = saida.preparar()
    momento = agora()
    por_caminho = {a["caminho"]: a for a in analise["incluidos"]}
    mapa = {
        "ferramenta": "ipd-code-security", "versao": VERSAO, "modo": modo,
        "projeto": os.path.basename(raiz.rstrip(os.sep)) or "projeto",
        "criado_em": momento.isoformat(timespec="seconds"),
        "criado_em_texto": momento.strftime("%d/%m/%Y %H:%M"),
        "fonte_lista": analise["fonte"], "total_listados": len(analise["todos"]),
        "parametros": {"lote_arquivos": args.lote_arquivos, "lote_linhas": args.lote_linhas,
                       "max_kb": args.max_kb, "com_testes": bool(args.com_testes)},
        "stack": analise["stack"], "versoes": analise["versoes"],
        "secoes_stacks": secoes_de_stack(analise["stack"], set(analise["sinais"])),
        "alertas": analise["alertas"],
        "arquivos": sorted(analise["incluidos"], key=lambda a: a["caminho"]),
        "pulados": analise["pulados"], "fora_rapida": analise["fora_rapida"], "lotes": lotes,
    }
    if diff:
        mapa.update({"base": diff["base"], "merge_base": diff["merge_base"], "removidos": diff["removidos"]})
    saida.escrever_json("mapa.json", mapa)
    escrever_lotes(saida, lotes, por_caminho, modo, diff)
    saida.escrever("superficie.md", texto_superficie(mapa, por_caminho))
    rotulo = {"completa": "revisão completa", "rapida": "revisão rápida", "diff": "revisão do que mudou desde " + mapa.get("base", "")}[modo]
    print("ICS · mapa pronto ({})".format(rotulo))
    print("  {} arquivo(s) para revisar · {} linhas · {} lote(s)".format(
        numero(len(mapa["arquivos"])), numero(sum(a["linhas"] for a in mapa["arquivos"])), len(lotes)))
    print("  {} fora da revisão (dependências, build, mídia, testes…) · detalhes em .ics/superficie.md".format(numero(len(mapa["pulados"]))))
    if modo == "rapida":
        print("  {} arquivo(s) de código ficaram fora da revisão rápida".format(numero(len(mapa["fora_rapida"]))))
    print("  Stack: " + (", ".join(mapa["stack"]) or "não identificada"))
    if mapa["alertas"]:
        contagem = {}
        for a in mapa["alertas"]:
            contagem[a["nivel"]] = contagem.get(a["nivel"], 0) + 1
        print("  Alertas: " + ", ".join("{} {}".format(v, ROTULO_ALERTA.get(k, k)) for k, v in contagem.items()))
    if modo == "completa" and len(mapa["arquivos"]) > PROJETO_GRANDE:
        print("  Projeto grande: considere começar pela revisão rápida (mapa --rapida).")
    if arquivado:
        print("  Revisão anterior guardada em " + arquivado)
    if not lotes:
        print("Nada para revisar com essas regras. Veja os motivos em .ics/superficie.md.")
    else:
        print("Próximo passo: leia .ics/superficie.md, escreva .ics/contexto.md e revise os lotes em .ics/lotes/.")
    return 0


# ---------------------------------------------------------------------------
# Conferência
# ---------------------------------------------------------------------------

CAMPOS_OBRIGATORIOS = ["id", "titulo", "lente", "categoria", "severidade", "veredito", "arquivo", "linha", "trecho",
                       "explicacao", "correcao"]
PROVA_FORTE = ["quem_dispara", "caminho", "travas_verificadas", "impacto_negocio"]


def _vazio(v):
    return v is None or (isinstance(v, str) and not v.strip()) or (isinstance(v, (list, dict)) and not v)


def _so_espacos(t):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", t or "")).strip()


def _alvo_do_trecho(trecho):
    primeira = ""
    for linha in str(trecho).split("\n"):
        if linha.strip():
            primeira = linha
            break
    partes = [p.strip() for p in mascarar(primeira).split("…") if p.strip()]
    if not partes:
        partes = [p.strip() for p in primeira.split("…") if p.strip()]
    return _so_espacos(max(partes, key=len)) if partes else ""


def _linha_tem(alvo, linha):
    return alvo in _so_espacos(linha) or alvo in _so_espacos(mascarar(linha))


def _textos_do_achado(a):
    campos = []
    for k in ("titulo", "trecho", "explicacao", "correcao", "prompt_correcao"):
        if isinstance(a.get(k), str):
            campos.append((k, a[k]))
    prova = a.get("prova")
    if isinstance(prova, dict):
        for k, v in prova.items():
            if isinstance(v, str):
                campos.append(("prova." + k, v))
    for i, v in enumerate(a.get("tambem_em") or []):
        if isinstance(v, str):
            campos.append(("tambem_em[{}]".format(i), v))
    return campos


def _mascarar_achado(a):
    for k in ("titulo", "trecho", "explicacao", "correcao", "prompt_correcao"):
        if isinstance(a.get(k), str):
            a[k] = mascarar(a[k])
    if isinstance(a.get("prova"), dict):
        for k, v in list(a["prova"].items()):
            if isinstance(v, str):
                a["prova"][k] = mascarar(v)


def conferir(raiz, corrigir=False, estrito=False, gravar=True):
    raiz = os.path.abspath(raiz)
    saida = Saida(raiz)
    caminho_mapa = saida.caminho("mapa.json")
    if not os.path.isfile(caminho_mapa):
        raise Erro("não achei .ics/mapa.json; rode primeiro: ics.py mapa <raiz>")
    mapa = ler_json_seguro(caminho_mapa, limite=256 * 1024 * 1024)
    if not isinstance(mapa, dict):
        raise Erro(".ics/mapa.json está corrompido; rode o mapa de novo")
    erros, avisos, corrigidos = [], [], []
    pasta_achados = saida.caminho("achados")
    arquivos_json = sorted(n for n in (os.listdir(pasta_achados) if os.path.isdir(pasta_achados) else [])
                           if n.endswith(".json") and not n.startswith("."))
    lotes_mapa = {l["nome"]: l["arquivos"] for l in mapa.get("lotes", [])}
    for nome in lotes_mapa:
        if nome + ".json" not in arquivos_json:
            erros.append("{}: falta o resultado (.ics/achados/{}.json)".format(nome, nome))
    lidos, pulados_rev = set(), {}
    achados, ids = [], {}
    cache_linhas = {}

    def linhas_do(rel):
        if rel not in cache_linhas:
            alvo = os.path.realpath(junta(raiz, rel))
            if os.path.commonpath([alvo, os.path.realpath(raiz)]) != os.path.realpath(raiz) or not os.path.isfile(alvo):
                cache_linhas[rel] = None
            else:
                try:
                    cache_linhas[rel] = linhas_de(ler_texto(alvo))
                except OSError:
                    cache_linhas[rel] = None
        return cache_linhas[rel]

    for nome_json in arquivos_json:
        rotulo = nome_json[:-5]
        caminho_json = os.path.join(pasta_achados, nome_json)
        try:
            dados = json.loads(ler_texto(caminho_json))
        except ValueError as e:
            erros.append("{}: JSON inválido ({})".format(nome_json, e))
            continue
        except OSError as e:
            erros.append("{}: não deu para ler ({})".format(nome_json, e))
            continue
        if not isinstance(dados, dict):
            erros.append("{}: o arquivo precisa ser um objeto com lote, arquivos_lidos, arquivos_pulados e achados".format(nome_json))
            continue
        mudou = False
        if dados.get("lote") != rotulo:
            avisos.append("{}: o campo \"lote\" deveria ser \"{}\"".format(nome_json, rotulo))
        if rotulo not in lotes_mapa and not rotulo.startswith("extra-"):
            avisos.append("{}: não corresponde a nenhum lote do mapa (use lote-NN ou extra-NN)".format(nome_json))
        for chave in ("arquivos_lidos", "arquivos_pulados", "achados"):
            if not isinstance(dados.get(chave), list):
                erros.append("{}: falta a lista \"{}\"".format(nome_json, chave))
        for c in dados.get("arquivos_lidos") or []:
            if isinstance(c, str):
                lidos.add(caminho_posix(c))
        for p in dados.get("arquivos_pulados") or []:
            if not isinstance(p, dict) or _vazio(p.get("arquivo")):
                erros.append("{}: item de arquivos_pulados sem \"arquivo\"".format(nome_json))
                continue
            if _vazio(p.get("motivo")):
                erros.append("{}: {} foi pulado sem motivo".format(nome_json, p.get("arquivo")))
            pulados_rev[caminho_posix(p["arquivo"])] = str(p.get("motivo") or "")
        for i, a in enumerate(dados.get("achados") or []):
            ref = "{} · achado {}".format(nome_json, a.get("id") if isinstance(a, dict) and a.get("id") else i + 1)
            if not isinstance(a, dict):
                erros.append(ref + ": precisa ser um objeto")
                continue
            for campo in CAMPOS_OBRIGATORIOS:
                if _vazio(a.get(campo)) and not (campo == "linha" and a.get(campo) == 0):
                    erros.append("{}: falta \"{}\"".format(ref, campo))
            norm = dict(a)
            for campo, validos in (("lente", LENTES), ("severidade", SEVERIDADES), ("veredito", VEREDITOS)):
                valor = normalizar(a.get(campo))
                if valor and valor not in validos:
                    erros.append("{}: {} \"{}\" não existe (use {})".format(ref, campo, a.get(campo), ", ".join(validos)))
                norm[campo] = valor
                if corrigir and valor in validos and a.get(campo) != valor:
                    a[campo] = valor
                    mudou = True
            categoria = normalizar(a.get("categoria"))
            norm["categoria"] = categoria
            if categoria and categoria not in CATEGORIAS:
                avisos.append("{}: categoria \"{}\" fora da lista".format(ref, a.get("categoria")))
            elif corrigir and categoria and a.get("categoria") != categoria:
                a["categoria"] = categoria
                mudou = True
            ident = str(a.get("id") or "")
            if ident:
                if ident in ids:
                    erros.append("{}: id repetido (também em {})".format(ref, ids[ident]))
                ids[ident] = nome_json
            arquivo = caminho_posix(a.get("arquivo") or "")
            norm["arquivo"] = arquivo
            try:
                linha = int(a.get("linha"))
            except (TypeError, ValueError):
                linha = 0
                if not _vazio(a.get("linha")):
                    erros.append("{}: linha precisa ser um número".format(ref))
            norm["linha"] = linha
            conteudo = linhas_do(arquivo) if arquivo else None
            if arquivo and conteudo is None:
                erros.append("{}: o arquivo {} não existe no projeto".format(ref, arquivo))
            elif arquivo and conteudo is not None:
                if linha < 1 or linha > max(1, len(conteudo)):
                    erros.append("{}: linha {} fora do arquivo {} ({} linhas)".format(ref, linha, arquivo, len(conteudo)))
                fim = a.get("linha_fim")
                if fim not in (None, ""):
                    try:
                        fim = int(fim)
                        if fim < linha or fim > len(conteudo):
                            avisos.append("{}: linha_fim {} fora do intervalo".format(ref, fim))
                    except (TypeError, ValueError):
                        avisos.append("{}: linha_fim precisa ser um número".format(ref))
                alvo = _alvo_do_trecho(a.get("trecho") or "")
                if alvo and len(alvo) < 4:
                    avisos.append("{}: trecho curto demais para conferir".format(ref))
                elif alvo and 1 <= linha <= len(conteudo):
                    perto = [n for n in range(max(1, linha - 3), min(len(conteudo), linha + 3) + 1)
                             if _linha_tem(alvo, conteudo[n - 1])]
                    if not perto:
                        todos_n = [n for n in range(1, len(conteudo) + 1) if _linha_tem(alvo, conteudo[n - 1])]
                        if todos_n and corrigir:
                            nova = min(todos_n, key=lambda n: abs(n - linha))
                            desloc = nova - linha
                            a["linha"] = nova
                            norm["linha"] = nova
                            if isinstance(a.get("linha_fim"), int):
                                a["linha_fim"] = a["linha_fim"] + desloc
                            mudou = True
                            corrigidos.append("{}: linha {} → {}".format(ref, linha, nova))
                            if len(todos_n) > 1:
                                avisos.append("{}: o trecho aparece {} vezes no arquivo; ficou a ocorrência mais perto ({})".format(
                                    ref, len(todos_n), nova))
                        elif todos_n:
                            erros.append("{}: o trecho não está perto da linha {}, mas aparece na linha {} (rode confere --corrigir)".format(
                                ref, linha, ", ".join(str(n) for n in todos_n[:5])))
                        else:
                            erros.append("{}: o trecho não foi encontrado em {}; copie a linha exata do arquivo".format(ref, arquivo))
            sev, ver = norm.get("severidade"), norm.get("veredito")
            prova = a.get("prova") if isinstance(a.get("prova"), dict) else {}
            if sev in ("critico", "alto") and ver in ("confirmado", "provavel"):
                faltam = [k for k in PROVA_FORTE if _vazio(prova.get(k))]
                if faltam:
                    erros.append("{}: {} {} sem prova completa (falta {})".format(ref, ROTULO_SEV[sev].lower(), ver, ", ".join(faltam)))
            if ver == "depende-de-configuracao" and _vazio(prova.get("depende_de")):
                erros.append("{}: depende-de-configuracao sem prova.depende_de (a pergunta para o dono)".format(ref))
            if ver == "duplicado" and _vazio(a.get("duplicado_de")):
                erros.append("{}: duplicado sem duplicado_de".format(ref))
            for k, texto in _textos_do_achado(a):
                for descricao, _t in achar_segredos(texto):
                    if segredo_publico(descricao):
                        continue
                    if corrigir:
                        _mascarar_achado(a)
                        mudou = True
                        corrigidos.append("{}: segredo mascarado em {}".format(ref, k))
                    else:
                        erros.append("{}: segredo inteiro em {} ({}); mostre só 4 caracteres e …".format(ref, k, descricao))
                    break
            norm["_origem"] = nome_json
            achados.append(norm)
        if corrigir and mudou:
            saida.escrever_json("achados/" + nome_json, dados)
    existentes = set(ids)
    for a in achados:
        ref = "{} · achado {}".format(a["_origem"], a.get("id"))
        if a.get("veredito") == "duplicado" and a.get("duplicado_de") and str(a["duplicado_de"]) not in existentes:
            avisos.append("{}: duplicado_de aponta para um id que não existe ({})".format(ref, a["duplicado_de"]))
        for outro in a.get("encadeia_com") or []:
            if str(outro) not in existentes:
                avisos.append("{}: encadeia_com aponta para um id que não existe ({})".format(ref, outro))
        for local in a.get("tambem_em") or []:
            arq = caminho_posix(str(local).rsplit(":", 1)[0]) if ":" in str(local) else caminho_posix(str(local))
            if linhas_do(arq) is None:
                avisos.append("{}: tambem_em aponta para arquivo inexistente ({})".format(ref, local))
    ativos = [a for a in achados if a.get("veredito") not in ("duplicado", "falso-positivo")]
    vistos = {}
    for a in ativos:
        chave = (a.get("arquivo"), a.get("categoria"))
        for outro in vistos.get(chave, []):
            if abs(int(outro.get("linha") or 0) - int(a.get("linha") or 0)) <= 2:
                avisos.append("possível duplicado: {} e {} ({}:{})".format(outro.get("id"), a.get("id"), a.get("arquivo"), a.get("linha")))
        vistos.setdefault(chave, []).append(a)
    no_mapa = set(c for lista in lotes_mapa.values() for c in lista)
    for nome, lista in sorted(lotes_mapa.items()):
        if nome + ".json" not in arquivos_json:
            continue
        for c in lista:
            if c not in lidos and c not in pulados_rev:
                erros.append("{}: {} não foi lido nem pulado com motivo".format(nome, c))
    fora = sorted(c for c in lidos if c not in no_mapa)
    if fora:
        avisos.append("{} arquivo(s) lido(s) fora do mapa: {}".format(len(fora), ", ".join(fora[:8])))
    if not os.path.isfile(saida.caminho("contexto.md")):
        avisos.append("falta .ics/contexto.md (o resumo do sistema em até 10 linhas)")
    cobertura ={"no_mapa": len(no_mapa), "lidos": len(no_mapa & lidos),
                 "pulados_pelo_revisor": len(no_mapa & set(pulados_rev) - lidos),
                 "faltando": len(no_mapa - lidos - set(pulados_rev)),
                 "fora_da_revisao": len(mapa.get("pulados", [])), "fora_rapida": len(mapa.get("fora_rapida", []))}
    por_sev = {s: 0 for s in SEVERIDADES}
    for a in ativos:
        if a.get("severidade") in por_sev:
            por_sev[a["severidade"]] += 1
    resultado = {"ferramenta": "ipd-code-security", "versao": VERSAO, "quando": agora().isoformat(timespec="seconds"),
                 "ok": not erros and not (estrito and avisos), "erros": erros, "avisos": avisos, "corrigidos": corrigidos,
                 "cobertura": cobertura, "achados": len(achados), "ativos": len(ativos), "por_severidade": por_sev}
    if gravar:
        saida.escrever_json("conferencia.json", resultado)
    return resultado, mapa, achados, pulados_rev


def imprimir_conferencia(r):
    cob = r["cobertura"]
    print("ICS · conferência: {} erro(s), {} aviso(s)".format(len(r["erros"]), len(r["avisos"])))
    print("  Cobertura: {} de {} arquivos lidos ({} pulados pelo revisor, {} faltando)".format(
        numero(cob["lidos"]), numero(cob["no_mapa"]), numero(cob["pulados_pelo_revisor"]), numero(cob["faltando"])))
    print("  Achados: {} ({} ativos) · ".format(r["achados"], r["ativos"]) +
          ", ".join("{} {}".format(v, ROTULO_SEV[k].lower()) for k, v in r["por_severidade"].items() if v))
    for c in r["corrigidos"][:40]:
        print("  corrigido · " + c)
    for e in r["erros"][:60]:
        print("  ERRO · " + e)
    if len(r["erros"]) > 60:
        print("  … e mais {} erro(s) em .ics/conferencia.json".format(len(r["erros"]) - 60))
    for a in r["avisos"][:40]:
        print("  aviso · " + a)
    if len(r["avisos"]) > 40:
        print("  … e mais {} aviso(s) em .ics/conferencia.json".format(len(r["avisos"]) - 40))


def cmd_confere(args):
    r, _m, _a, _p = conferir(args.raiz, corrigir=args.corrigir, estrito=args.estrito)
    imprimir_conferencia(r)
    if r["ok"]:
        print("Tudo certo para o relatório." if not r["avisos"] else "Sem erros. Explique os avisos ou corrija antes do relatório.")
        return 0
    return 1


# ---------------------------------------------------------------------------
# Relatório
# ---------------------------------------------------------------------------

ORDEM_SEV = {s: i for i, s in enumerate(SEVERIDADES)}
ORDEM_VEREDITO = {"confirmado": 0, "provavel": 1, "depende-de-configuracao": 2, "aceito": 3, "duplicado": 4, "falso-positivo": 5}


def ordenar(achados):
    return sorted(achados, key=lambda a: (ORDEM_SEV.get(a.get("severidade"), 9), ORDEM_VEREDITO.get(a.get("veredito"), 9),
                                          0 if a.get("lente") == "seguranca" else 1, str(a.get("id"))))


def local_do(a):
    fim = a.get("linha_fim")
    try:
        fim = int(fim) if fim not in (None, "") else None
    except (TypeError, ValueError):
        fim = None
    if fim and fim != a.get("linha"):
        return "{}:{}-{}".format(a.get("arquivo"), a.get("linha"), fim)
    return "{}:{}".format(a.get("arquivo"), a.get("linha"))


def prompt_do(a):
    if isinstance(a.get("prompt_correcao"), str) and a["prompt_correcao"].strip():
        return mascarar(a["prompt_correcao"].strip())
    fim = a.get("linha_fim") or a.get("linha")
    if fim != a.get("linha"):
        onde = "linhas {} a {}".format(a.get("linha"), fim)
    else:
        onde = "linha {}".format(a.get("linha"))
    partes = ["Corrija um problema em {} ({}).".format(a.get("arquivo"), onde), "",
              "Problema: {}. {}".format(str(a.get("titulo", "")).rstrip("."), a.get("explicacao", ""))]
    if a.get("tambem_em"):
        partes.append("Também em: " + ", ".join(str(x) for x in a["tambem_em"]))
    partes += ["Correção esperada: " + str(a.get("correcao", "")), "", "Regras:",
               "- Antes de corrigir, escreva um teste (ou um roteiro de verificação) que mostra o problema acontecendo.",
               "- Faça a menor mudança que resolve. Não mexa em outras partes.",
               "- Depois, rode o teste e mostre que passou.",
               "- Mostre o diff e explique em 3 linhas o que mudou.",
               "- Não faça commit nem push. Não use chaves ou dados reais."]
    if a.get("categoria") in ("banco-aberto", "dados-e-banco") or str(a.get("arquivo", "")).lower().endswith(".sql"):
        partes.append("- Gere a migration em arquivo novo, não aplique, e diga como testar fora da produção.")
    if a.get("categoria") == "segredo-exposto":
        partes.append("- Lembre o dono de trocar a chave no provedor: apagar do código não desfaz o vazamento.")
    return mascarar("\n".join(partes))


def ler_opcional(caminho, limite=64 * 1024):
    try:
        if os.path.isfile(caminho) and not os.path.islink(caminho):
            return ler_texto(caminho, limite).strip()
    except OSError:
        pass
    return ""


def agrupar(achados):
    ativos = [a for a in achados if a.get("veredito") in ("confirmado", "provavel")]
    painel = ordenar([a for a in achados if a.get("veredito") == "depende-de-configuracao"])
    aceitos = ordenar([a for a in achados if a.get("veredito") == "aceito"])
    descartados = ordenar([a for a in achados if a.get("veredito") in ("duplicado", "falso-positivo")])
    ondas = []
    for chave, nome, prazo, sevs in ONDAS:
        lista = ordenar([a for a in ativos if a.get("severidade") in sevs])
        if lista:
            ondas.append((chave, nome, prazo, lista))
    prioridade = [a for _c, _n, _p, lista in ondas for a in lista]
    primeiros = (prioridade + painel)[:3]
    return ondas, painel, aceitos, descartados, primeiros


def perguntas_ao_dono(achados):
    """Achados confirmados ou prováveis que deixaram uma pergunta para o dono em prova.depende_de."""
    return ordenar([a for a in achados if a.get("veredito") in ("confirmado", "provavel")
                    and isinstance(a.get("prova"), dict) and not _vazio(a["prova"].get("depende_de"))])


def onda_de(a):
    for _chave, nome, prazo, sevs in ONDAS:
        if a.get("severidade") in sevs:
            return "{} ({})".format(nome, prazo)
    return ""


def texto_modo(mapa):
    if mapa.get("modo") == "rapida":
        return "revisão rápida (parcial)"
    if mapa.get("modo") == "diff":
        return "revisão do que mudou desde {}".format(mapa.get("base", "a base"))
    return "revisão completa"


def frase_cobertura(mapa, cob):
    if mapa.get("modo") == "rapida":
        return ("Revisão rápida: {} arquivos mais arriscados lidos de {} selecionados; {} arquivos de código ficaram de "
                "fora.").format(numero(cob["lidos"]), numero(cob["no_mapa"]), numero(cob["fora_rapida"]))
    if mapa.get("modo") == "diff":
        return "Só o que mudou desde {}: {} de {} arquivos alterados lidos.".format(
            mapa.get("base", "a base"), numero(cob["lidos"]), numero(cob["no_mapa"]))
    if not cob["fora_da_revisao"]:
        return "{} de {} arquivos selecionados lidos; nada do projeto ficou de fora do mapa.".format(
            numero(cob["lidos"]), numero(cob["no_mapa"]))
    return "{} de {} arquivos selecionados lidos; o mapa deixou {} de fora (motivos abaixo).".format(
        numero(cob["lidos"]), numero(cob["no_mapa"]), numero(cob["fora_da_revisao"]))


def _cerca(texto):
    maior = max([len(m) for m in re.findall(r"`+", texto)] + [0])
    return "`" * max(3, maior + 1)


def relatorio_md(ctx):
    mapa, r, achados = ctx["mapa"], ctx["conferencia"], ctx["achados"]
    ondas, painel, aceitos, descartados, primeiros = agrupar(achados)
    perguntas = perguntas_ao_dono(achados)
    por_sev, cob = ctx["placar"], r["cobertura"]
    L = ["# IPD Code Security · {}".format(mapa.get("projeto")), "",
         "{} · {} · IPD Code Security {}".format(data_extenso(ctx["momento"]), texto_modo(mapa), VERSAO), ""]
    if ctx["forcado"]:
        L += ["> **Atenção:** relatório gerado com a conferência apontando {} erro(s). Os números podem estar "
              "incompletos.".format(len(r["erros"])), ""]
    L += ["## Resumo para o dono", "", mascarar(ctx["resumo"]) or "_O revisor não escreveu o resumo (.ics/resumo.md)._", ""]
    L += ["## Placar", "", "| Crítico | Alto | Médio | Baixo | Info |", "|---|---|---|---|---|",
          "| {} | {} | {} | {} | {} |".format(*[por_sev[s] for s in SEVERIDADES]), "",
          "Segurança: {} · Engenharia: {} · Checar no painel: {}".format(ctx["por_lente"]["seguranca"],
                                                                         ctx["por_lente"]["engenharia"],
                                                                         len(painel) + len(perguntas)), ""]
    if primeiros:
        L += ["## Corrija primeiro", ""]
        for i, a in enumerate(primeiros, 1):
            L.append("{}. **{}** · `{}` · {} · {}".format(i, mascarar(a.get("titulo")), local_do(a),
                                                          ROTULO_SEV.get(a.get("severidade"), ""), onda_de(a) or "checar no painel"))
        L.append("")

    def bloco(a):
        out = ["### [{}] {} · `{}`".format(ROTULO_SEV.get(a.get("severidade"), ""), mascarar(a.get("titulo")), a.get("id")), "",
               "{} · {} · {}".format(ROTULO_LENTE.get(a.get("lente"), a.get("lente")),
                                     ROTULO_CATEGORIA.get(a.get("categoria"), a.get("categoria")),
                                     ROTULO_VEREDITO.get(a.get("veredito"), a.get("veredito"))), "",
               "`{}`".format(local_do(a))]
        if a.get("tambem_em"):
            out.append("Também em: " + ", ".join("`{}`".format(x) for x in a["tambem_em"]))
        trecho = mascarar(str(a.get("trecho", "")))
        cerca = _cerca(trecho)
        out += ["", cerca, trecho, cerca, "", "**O problema:** " + mascarar(str(a.get("explicacao", "")))]
        prova = a.get("prova") if isinstance(a.get("prova"), dict) else {}
        itens = [(rot, prova.get(k)) for k, rot in (("quem_dispara", "Quem dispara"), ("caminho", "Caminho"),
                                                     ("travas_verificadas", "Travas conferidas"),
                                                     ("impacto_negocio", "O que o negócio perde"),
                                                     ("depende_de", "Depende de"), ("reproducao", "Como provar no teste"))
                 if not _vazio(prova.get(k))]
        if itens:
            out += ["", "**Prova**", ""] + ["- {}: {}".format(rot, mascarar(str(v))) for rot, v in itens]
        out += ["", "**Como corrigir:** " + mascarar(str(a.get("correcao", "")))]
        prompt = prompt_do(a)
        cerca = _cerca(prompt)
        out += ["", "<details><summary>Prompt para corrigir</summary>", "", cerca + "text", prompt, cerca, "", "</details>", ""]
        return out

    for _chave, nome, prazo, lista in ondas:
        L += ["## {} · {}".format(nome, prazo), ""]
        for a in lista:
            L += bloco(a)
    if painel or perguntas:
        L += ["## Checar no painel", "", "Estes dependem de configuração fora do código. Responda a pergunta de cada um.", ""]
        for a in painel:
            L += bloco(a)
        if perguntas:
            L += ["**Perguntas de achados acima**", ""]
            for a in perguntas:
                L.append("- `{}` {}: {}".format(a.get("id"), mascarar(a.get("titulo")),
                                                sem_quebra(mascarar(str(a["prova"]["depende_de"])), 240)))
            L.append("")
    if aceitos:
        L += ["## Aceitos (riscos conhecidos)", ""]
        for a in aceitos:
            L += bloco(a)
    if descartados:
        L += ["## Descartados pelo revisor (falso positivo ou repetido)", ""]
        for a in descartados:
            L.append("- `{}` {} · {} · {}".format(a.get("id"), mascarar(a.get("titulo")),
                                                  ROTULO_VEREDITO.get(a.get("veredito"), a.get("veredito")),
                                                  sem_quebra(mascarar(str(a.get("explicacao", ""))), 160)))
        L.append("")
    L += ["## Cobertura", "", frase_cobertura(mapa, cob), ""]
    if ctx["pulados_revisor"]:
        L += ["Pulados pelo revisor:", ""] + ["- `{}`: {}".format(c, mascarar(m)) for c, m in sorted(ctx["pulados_revisor"].items())] + [""]
    if ctx["motivos_fora"]:
        L += ["Fora da revisão (decidido pelo mapa):", ""] + ["- {}: {}".format(m, n) for m, n in ctx["motivos_fora"]] + [""]
    if mapa.get("alertas"):
        L += ["## Pistas automáticas do mapa", ""] + ["- **{}** · {}".format(ROTULO_ALERTA.get(a["nivel"], a["nivel"]), mascarar(a["texto"]))
                                                       for a in mapa["alertas"]] + [""]
    if ctx["contexto"]:
        L += ["## Sobre o sistema (entendimento do revisor)", "", mascarar(ctx["contexto"]), ""]
    L += ["---", "", AVISO_FINAL, "",
          "Gerado pela IPD Code Security {} · Oficina IPD · MIT · {}".format(VERSAO, REPO.replace("https://", ""))]
    return "\n".join(L) + "\n"


AVISO_FINAL = ("A ICS é uma revisão de código feita por IA com conferência automática. Ela não testa o sistema no ar, não "
               "substitui teste de invasão autorizado nem auditoria profissional, e pode errar. Achados \"provável\" e "
               "\"depende de configuração\" pedem checagem antes de qualquer decisão.")

SIMBOLO = ('<svg class="simbolo" viewBox="12 14.6 96 96" aria-hidden="true">'
           '<path d="M60 20L25.4 40L25.4 80L60 100L94.6 80L94.6 40Z" fill="none" stroke="currentColor" stroke-width="2.5" '
           'stroke-linejoin="round" opacity="0.22"/><path d="M60 60L25.4 40M60 60L94.6 40M60 60L60 100" fill="none" '
           'stroke="currentColor" stroke-width="6" stroke-linecap="round"/><circle cx="25.4" cy="40" r="6.5" fill="currentColor"/>'
           '<circle cx="94.6" cy="40" r="6.5" fill="currentColor"/><circle cx="60" cy="100" r="6.5" fill="currentColor"/>'
           '<circle cx="60" cy="60" r="9" fill="#52B788"/></svg>')

CSS = r"""
:root{--fundo:#090B0A;--texto:#F2F1EB;--texto-2:#B5B8B2;--texto-3:#999F98;--fio:rgba(255,255,255,.09);
--fio-forte:rgba(255,255,255,.16);--verde:#52B788;--verde-texto:#63C896;--verde-hover:#6FD3A3;--tinta-botao:#04130C;
--laranja:#FF9859;--risco:#E5534B;--card:rgba(14,18,15,.72);--codigo:rgba(0,0,0,.38);
--destaque:linear-gradient(150deg,#16281e,#0f1813);--destaque-fio:#2f6b4c;
--sans:'Geist',system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;
--mono:'Geist Mono',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
--impacto:'Anton',Impact,'Arial Narrow',sans-serif}
*{box-sizing:border-box}
html{background:var(--fundo)}
body{margin:0;background:var(--fundo);color:var(--texto);font:16px/1.6 var(--sans);-webkit-font-smoothing:antialiased;
text-rendering:optimizeLegibility}
.pagina{max-width:1040px;margin:0 auto;padding:44px 28px 88px}
a{color:var(--verde-texto);text-decoration:none}
a:hover{color:var(--verde-hover);text-decoration:underline}
.rotulo{font:500 11px/1.5 var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--texto-3)}
.topo{display:flex;align-items:center;justify-content:space-between;gap:16px;padding-bottom:18px;border-bottom:1px solid var(--fio)}
.marca{display:flex;align-items:center;gap:12px;color:var(--texto)}
.simbolo{width:30px;height:30px;flex:none}
h1{font:400 clamp(42px,7.4vw,86px)/.98 var(--impacto);text-transform:uppercase;margin:40px 0 14px;overflow-wrap:anywhere}
h2{font:600 30px/1.15 var(--sans);letter-spacing:-.045em;margin:68px 0 18px}
h3{font:600 20px/1.3 var(--sans);letter-spacing:-.02em;margin:10px 0 6px}
.ponto{color:var(--laranja)}
.verde{color:var(--verde-texto)}
.sub{color:var(--texto-2);font-size:15px;margin:0}
.destaque{background:var(--destaque);border:1px solid var(--destaque-fio);border-radius:4px;padding:26px 30px;margin-top:34px}
.destaque p,.destaque li{font-size:17px;line-height:1.65;color:var(--texto)}
.destaque p:first-of-type{margin-top:10px}
.aviso-forcado{border:1px solid var(--fio-forte);border-left:3px solid var(--laranja);border-radius:3px;padding:12px 16px;
margin-top:26px;color:var(--texto-2);font-size:15px}
.placar{display:grid;grid-template-columns:repeat(5,1fr);gap:1px;background:var(--fio);border:1px solid var(--fio);
border-radius:4px;overflow:hidden;margin-top:6px}
.placar div{background:var(--fundo);padding:18px 20px}
.placar b{display:block;font:500 44px/1 var(--mono);letter-spacing:-.03em;margin-top:12px;color:var(--texto)}
.placar .zero b{color:var(--texto-3)}
.bolinha{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:8px;vertical-align:1px;background:var(--texto-3)}
.sev-critico .bolinha{background:var(--risco)}
.sev-alto .bolinha{background:var(--laranja)}
.sev-medio .bolinha{background:var(--texto-2)}
.linha-lentes{margin:14px 0 0;color:var(--texto-2);font-size:14px;font-family:var(--mono)}
ol.primeiro{list-style:none;counter-reset:n;padding:0;margin:0;border-top:1px solid var(--fio)}
ol.primeiro li{counter-increment:n;display:grid;grid-template-columns:44px 1fr;gap:8px;padding:16px 0;border-bottom:1px solid var(--fio)}
ol.primeiro li:before{content:counter(n,decimal-leading-zero);font:500 13px/1.9 var(--mono);color:var(--verde-texto)}
ol.primeiro strong{font-weight:600}
ul.perguntas{list-style:none;padding:0;margin:8px 0 0;border-top:1px solid var(--fio)}
ul.perguntas li{padding:14px 0;border-bottom:1px solid var(--fio);color:var(--texto-2)}
ul.perguntas strong{font-weight:600;color:var(--texto)}
.meta{font:13px/1.6 var(--mono);color:var(--texto-3)}
.filtros{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin:28px 0 0;padding:12px 0;position:sticky;top:0;z-index:2;
background:var(--fundo);border-bottom:1px solid var(--fio)}
.filtros .rotulo{margin-right:4px}
.filtros .sep{width:1px;height:22px;background:var(--fio-forte);margin:0 6px}
button{font:500 11px/1 var(--mono);letter-spacing:.1em;text-transform:uppercase;background:transparent;color:var(--texto-2);
border:1px solid var(--fio-forte);border-radius:3px;padding:9px 12px;cursor:pointer}
button:hover{color:var(--texto);border-color:var(--texto-3)}
button[aria-pressed="true"]{background:var(--verde);color:var(--tinta-botao);border-color:var(--verde)}
button:focus-visible,summary:focus-visible,a:focus-visible{outline:2px solid var(--verde-texto);outline-offset:2px}
.onda-cab{display:flex;align-items:baseline;gap:14px;margin:56px 0 6px}
.onda-cab h2{margin:0}
.card{background:var(--card);border:1px solid var(--fio);border-radius:4px;padding:22px 24px;margin:14px 0}
.card-topo{display:flex;flex-wrap:wrap;align-items:center;gap:8px 18px}
.card-topo .id{margin-left:auto}
.chip{font:600 11px/1.5 var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--texto)}
.local{font:13px/1.6 var(--mono);color:var(--verde-texto);overflow-wrap:anywhere}
.tambem{font:12px/1.6 var(--mono);color:var(--texto-3);overflow-wrap:anywhere}
pre{font:13px/1.6 var(--mono);background:var(--codigo);border:1px solid var(--fio);border-radius:3px;padding:12px 14px;
margin:12px 0;white-space:pre-wrap;overflow-wrap:anywhere;color:var(--texto)}
code{font-family:var(--mono);font-size:.92em}
.card p{margin:10px 0;color:var(--texto-2)}
.card p strong{color:var(--texto);font-weight:600}
dl.prova{display:grid;grid-template-columns:180px 1fr;gap:8px 18px;margin:14px 0;padding:14px 0;border-top:1px solid var(--fio);
border-bottom:1px solid var(--fio)}
dl.prova dt{font:500 11px/1.9 var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--texto-3)}
dl.prova dd{margin:0;color:var(--texto-2);font-size:15px}
details{margin-top:10px}
summary{cursor:pointer;font:500 11px/1.8 var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--texto-2)}
summary:hover{color:var(--texto)}
.prompt-acoes{display:flex;justify-content:flex-end}
table{width:100%;border-collapse:collapse;font-size:14px;margin-top:8px}
th,td{text-align:left;padding:10px 12px;border-bottom:1px solid var(--fio);vertical-align:top}
th{font:500 11px/1.5 var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--texto-3)}
td{color:var(--texto-2)}
ul.limpa{padding-left:18px;color:var(--texto-2)}
ul.limpa li{margin:6px 0}
.rodape{margin-top:80px;padding-top:22px;border-top:1px solid var(--fio);color:var(--texto-3);font-size:13px;line-height:1.7}
.rodape p{margin:6px 0}
[hidden]{display:none!important}
@media (max-width:760px){.pagina{padding:28px 18px 64px}.placar{grid-template-columns:repeat(3,1fr)}
dl.prova{grid-template-columns:1fr}.card-topo .id{margin-left:0}}
@media print{:root{--fundo:#F2F1EB;--texto:#0E1410;--texto-2:#434B45;--texto-3:#646C66;--verde-texto:#1D7A51;--laranja:#B04A12;
--card:#E7E6DE;--codigo:#FFFFFF;--fio:rgba(14,20,16,.14);--fio-forte:rgba(14,20,16,.24);--destaque:#E7E6DE;--destaque-fio:#1D7A51}
.filtros,button{display:none!important}.card{break-inside:avoid}h2{break-after:avoid}.pagina{padding:0}}
"""

JS = r"""
(function(){
  var filtro={lente:'todas',sev:{critico:1,alto:1,medio:1,baixo:1,info:1}};
  var barra=document.querySelector('.filtros'); if(barra){barra.hidden=false;}
  function aplicar(){
    document.querySelectorAll('.card[data-sev]').forEach(function(c){
      var ok=(filtro.lente==='todas'||c.getAttribute('data-lente')===filtro.lente)&&filtro.sev[c.getAttribute('data-sev')];
      c.hidden=!ok;
    });
    document.querySelectorAll('section.grupo').forEach(function(s){
      s.hidden=s.querySelectorAll('.card[data-sev]:not([hidden])').length===0;
    });
  }
  document.querySelectorAll('[data-lente-botao]').forEach(function(b){
    b.addEventListener('click',function(){
      filtro.lente=b.getAttribute('data-lente-botao');
      document.querySelectorAll('[data-lente-botao]').forEach(function(x){x.setAttribute('aria-pressed',x===b?'true':'false');});
      aplicar();
    });
  });
  document.querySelectorAll('[data-sev-botao]').forEach(function(b){
    b.addEventListener('click',function(){
      var s=b.getAttribute('data-sev-botao'); filtro.sev[s]=filtro.sev[s]?0:1;
      b.setAttribute('aria-pressed',filtro.sev[s]?'true':'false'); aplicar();
    });
  });
  document.querySelectorAll('button.copiar').forEach(function(b){
    b.addEventListener('click',function(){
      var alvo=document.getElementById(b.getAttribute('data-alvo')); if(!alvo){return;}
      var texto=alvo.textContent;
      function feito(){b.textContent='Copiado';setTimeout(function(){b.textContent='Copiar prompt';},1600);}
      function reserva(){var r=document.createRange();r.selectNodeContents(alvo);var s=window.getSelection();
        s.removeAllRanges();s.addRange(r);try{document.execCommand('copy');feito();}catch(e){}}
      if(navigator.clipboard&&window.isSecureContext){navigator.clipboard.writeText(texto).then(feito,reserva);}else{reserva();}
    });
  });
})();
"""


def _esc(texto):
    return html.escape(mascarar(str(texto if texto is not None else "")), quote=True)


def _inline(texto):
    t = _esc(texto)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)


def md_simples(texto):
    saida = []
    for bloco in re.split(r"\n\s*\n", (texto or "").strip()):
        linhas = [l.rstrip() for l in bloco.split("\n") if l.strip()]
        if not linhas:
            continue
        if all(re.match(r"\s*[-*]\s+", l) for l in linhas):
            saida.append('<ul class="limpa">' + "".join("<li>" + _inline(re.sub(r"^\s*[-*]\s+", "", l)) + "</li>" for l in linhas) + "</ul>")
        elif all(re.match(r"\s*\d+[.)]\s+", l) for l in linhas):
            saida.append('<ol>' + "".join("<li>" + _inline(re.sub(r"^\s*\d+[.)]\s+", "", l)) + "</li>" for l in linhas) + "</ol>")
        else:
            linhas = [re.sub(r"^\s*(#{1,6}|>)\s*", "", l) for l in linhas]
            linhas = [l for l in linhas if l.strip()]
            if linhas:
                saida.append("<p>" + "<br>".join(_inline(l) for l in linhas) + "</p>")
    return "\n".join(saida)


def _fontes_css():
    regras = []
    for arquivo, familia, peso in (("geist.woff2", "Geist", "100 900"), ("geist-mono.woff2", "Geist Mono", "100 900"),
                                   ("anton.woff2", "Anton", "400")):
        caminho = os.path.join(FONTES, arquivo)
        try:
            with open(caminho, "rb") as f:
                dados = base64.b64encode(f.read()).decode("ascii")
        except OSError:
            continue
        regras.append("@font-face{font-family:'%s';src:url(data:font/woff2;base64,%s) format('woff2');font-weight:%s;"
                      "font-style:normal;font-display:swap}" % (familia, dados, peso))
    return "\n".join(regras)


def _ancora(a):
    return "achado-" + re.sub(r"[^A-Za-z0-9_-]", "-", str(a.get("id")))


def card_html(a, n):
    sev = a.get("severidade") if a.get("severidade") in SEVERIDADES else "info"
    lente = a.get("lente") if a.get("lente") in LENTES else "seguranca"
    pid = "prompt-{}".format(n)
    h = ['<article class="card sev-{}" data-sev="{}" data-lente="{}" id="{}">'.format(sev, sev, lente, _ancora(a)),
         '<div class="card-topo"><span class="chip"><i class="bolinha"></i>{}</span><span class="rotulo">{} · {}</span>'
         '<span class="rotulo">{}</span><span class="rotulo id">{}</span></div>'.format(
             ROTULO_SEV[sev], ROTULO_LENTE[lente], _esc(ROTULO_CATEGORIA.get(a.get("categoria"), a.get("categoria"))),
             _esc(ROTULO_VEREDITO.get(a.get("veredito"), a.get("veredito"))), _esc(a.get("id"))),
         "<h3>{}</h3>".format(_esc(a.get("titulo"))),
         '<div class="local">{}</div>'.format(_esc(local_do(a)))]
    if a.get("tambem_em"):
        h.append('<div class="tambem">Também em: {}</div>'.format(", ".join(_esc(x) for x in a["tambem_em"])))
    h.append("<pre><code>{}</code></pre>".format(_esc(a.get("trecho"))))
    h.append("<p><strong>O problema.</strong> {}</p>".format(_esc(a.get("explicacao"))))
    prova = a.get("prova") if isinstance(a.get("prova"), dict) else {}
    itens = [(rot, prova.get(k)) for k, rot in (("quem_dispara", "Quem dispara"), ("caminho", "Caminho"),
                                                 ("travas_verificadas", "Travas conferidas"),
                                                 ("impacto_negocio", "O que o negócio perde"), ("depende_de", "Depende de"),
                                                 ("reproducao", "Como provar no teste")) if not _vazio(prova.get(k))]
    if itens:
        h.append('<dl class="prova">' + "".join("<dt>{}</dt><dd>{}</dd>".format(rot, _esc(v)) for rot, v in itens) + "</dl>")
    h.append("<p><strong>Como corrigir.</strong> {}</p>".format(_esc(a.get("correcao"))))
    h.append('<details><summary>Prompt para corrigir</summary><pre id="{}">{}</pre><div class="prompt-acoes">'
             '<button class="copiar" type="button" data-alvo="{}">Copiar prompt</button></div></details>'.format(
                 pid, html.escape(prompt_do(a)), pid))
    h.append("</article>")
    return "\n".join(h)


def relatorio_html(ctx):
    mapa, r, achados = ctx["mapa"], ctx["conferencia"], ctx["achados"]
    ondas, painel, aceitos, descartados, primeiros = agrupar(achados)
    perguntas = perguntas_ao_dono(achados)
    por_sev, cob = ctx["placar"], r["cobertura"]
    nonce = secrets.token_urlsafe(16)
    projeto = str(mapa.get("projeto") or "projeto")
    n = 0
    corpo = ['<div class="pagina">',
             '<header class="topo"><div class="marca">{}<span class="rotulo" style="color:var(--texto)">IPD Code Security'
             '</span></div><span class="rotulo">Relatório · {}</span></header>'.format(SIMBOLO, _esc(data_extenso(ctx["momento"]))),
             '<h1>Revisão de <span class="verde">{}</span><span class="ponto">.</span></h1>'.format(_esc(projeto)),
             '<p class="sub">{} · {} · {}</p>'.format(_esc(texto_modo(mapa).capitalize()),
                                                     _esc(frase_cobertura(mapa, cob)),
                                                     _esc(", ".join(mapa.get("stack") or []) or "stack não identificada"))]
    if ctx["forcado"]:
        corpo.append('<div class="aviso-forcado">Relatório gerado com a conferência apontando {} erro(s). Os números podem '
                     'estar incompletos.</div>'.format(len(r["erros"])))
    resumo = md_simples(ctx["resumo"]) if ctx["resumo"] else "<p>O revisor não escreveu o resumo (.ics/resumo.md).</p>"
    corpo.append('<section class="destaque"><span class="rotulo">Resumo para o dono</span>{}</section>'.format(resumo))
    corpo.append('<h2>Placar<span class="ponto">.</span></h2><div class="placar">')
    for s in SEVERIDADES:
        corpo.append('<div class="sev-{}{}"><span class="rotulo"><i class="bolinha"></i>{}</span><b>{}</b></div>'.format(
            s, " zero" if not por_sev[s] else "", ROTULO_SEV[s], por_sev[s]))
    corpo.append("</div>")
    corpo.append('<p class="linha-lentes">Segurança {} · Engenharia {} · Checar no painel {} · Descartados {}</p>'.format(
        ctx["por_lente"]["seguranca"], ctx["por_lente"]["engenharia"], len(painel) + len(perguntas), len(descartados)))
    if primeiros:
        corpo.append('<h2>Corrija <span class="verde">primeiro</span><span class="ponto">.</span></h2><ol class="primeiro">')
        for a in primeiros:
            corpo.append('<li><div><a href="#{}"><strong>{}</strong></a><div class="meta">{} · {} · {}</div></div></li>'.format(
                _ancora(a), _esc(a.get("titulo")), _esc(local_do(a)), ROTULO_SEV.get(a.get("severidade"), ""),
                _esc(onda_de(a) if a.get("veredito") != "depende-de-configuracao" else "checar no painel")))
        corpo.append("</ol>")
    if ondas or painel:
        corpo.append('<div class="filtros" hidden><span class="rotulo">Mostrar</span>'
                     '<button type="button" data-lente-botao="todas" aria-pressed="true">Tudo</button>'
                     '<button type="button" data-lente-botao="seguranca" aria-pressed="false">Segurança</button>'
                     '<button type="button" data-lente-botao="engenharia" aria-pressed="false">Engenharia</button>'
                     '<span class="sep"></span>' + "".join(
                         '<button type="button" data-sev-botao="{}" aria-pressed="true">{}</button>'.format(s, ROTULO_SEV[s])
                         for s in SEVERIDADES) + "</div>")
    for _chave, nome, prazo, lista in ondas:
        corpo.append('<section class="grupo"><div class="onda-cab"><h2>{} · <span class="verde">{}</span><span class="ponto">.</span>'
                     '</h2><span class="rotulo">{} achado(s)</span></div>'.format(nome, prazo, len(lista)))
        for a in lista:
            n += 1
            corpo.append(card_html(a, n))
        corpo.append("</section>")
    if painel or perguntas:
        corpo.append('<section class="grupo"><div class="onda-cab"><h2>Checar no <span class="verde">painel</span>'
                     '<span class="ponto">.</span></h2><span class="rotulo">{} item(ns)</span></div>'
                     '<p class="sub">Dependem de configuração fora do código (Supabase, Vercel, provedor). Responda a pergunta de '
                     'cada um.</p>'.format(len(painel) + len(perguntas)))
        for a in painel:
            n += 1
            corpo.append(card_html(a, n))
        if perguntas:
            corpo.append('<span class="rotulo">Perguntas de achados acima</span><ul class="perguntas">')
            for a in perguntas:
                corpo.append('<li><a href="#{}"><strong>{}</strong></a><div>{}</div><div class="meta">{} · {}</div></li>'.format(
                    _ancora(a), _esc(a.get("titulo")), _esc(a["prova"]["depende_de"]), _esc(a.get("id")), _esc(local_do(a))))
            corpo.append("</ul>")
        corpo.append("</section>")
    if aceitos:
        corpo.append('<h2>Aceitos<span class="ponto">.</span></h2><details><summary>{} risco(s) conhecido(s), mantidos de '
                     'propósito</summary>'.format(len(aceitos)))
        for a in aceitos:
            n += 1
            corpo.append(card_html(a, n))
        corpo.append("</details>")
    corpo.append('<h2>Cobertura<span class="ponto">.</span></h2><p class="sub">{}</p>'.format(_esc(frase_cobertura(mapa, cob))))
    corpo.append('<table><tr><th>Selecionados</th><th>Lidos</th><th>Pulados pelo revisor</th><th>Fora (mapa)</th>{}</tr>'
                 '<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td>{}</tr></table>'.format(
                     "<th>Fora (rápida)</th>" if mapa.get("modo") == "rapida" else "",
                     numero(cob["no_mapa"]), numero(cob["lidos"]), numero(cob["pulados_pelo_revisor"]),
                     numero(cob["fora_da_revisao"]),
                     "<td>{}</td>".format(numero(cob["fora_rapida"])) if mapa.get("modo") == "rapida" else ""))
    if ctx["pulados_revisor"]:
        corpo.append("<details><summary>Pulados pelo revisor ({})</summary><ul class=\"limpa\">{}</ul></details>".format(
            len(ctx["pulados_revisor"]), "".join("<li><code>{}</code>: {}</li>".format(_esc(c), _esc(m))
                                                 for c, m in sorted(ctx["pulados_revisor"].items()))))
    if ctx["motivos_fora"]:
        corpo.append("<details><summary>Fora da revisão, decidido pelo mapa ({})</summary><ul class=\"limpa\">{}</ul></details>".format(
            cob["fora_da_revisao"], "".join("<li>{}: {}</li>".format(_esc(m), q) for m, q in ctx["motivos_fora"])))
    if mapa.get("alertas"):
        corpo.append("<details><summary>Pistas automáticas do mapa ({})</summary><ul class=\"limpa\">{}</ul></details>".format(
            len(mapa["alertas"]), "".join("<li><strong>{}</strong> · {}</li>".format(
                _esc(ROTULO_ALERTA.get(a["nivel"], a["nivel"])), _esc(a["texto"])) for a in mapa["alertas"])))
    if descartados:
        corpo.append("<details><summary>Descartados pelo revisor: falso positivo ou repetido ({})</summary><table><tr><th>Id</th><th>Achado</th>"
                     "<th>Veredito</th><th>Por quê</th></tr>{}</table></details>".format(
                         len(descartados), "".join("<tr><td><code>{}</code></td><td>{}</td><td>{}</td><td>{}</td></tr>".format(
                             _esc(a.get("id")), _esc(a.get("titulo")), _esc(ROTULO_VEREDITO.get(a.get("veredito"), "")),
                             _esc(sem_quebra(str(a.get("explicacao", "")), 200))) for a in descartados)))
    if ctx["contexto"]:
        corpo.append("<details><summary>Sobre o sistema (entendimento do revisor)</summary>{}</details>".format(md_simples(ctx["contexto"])))
    corpo.append('<footer class="rodape"><p>{}</p><p>Gerado pela IPD Code Security {} · Oficina IPD · MIT · {}</p></footer>'.format(
        _esc(AVISO_FINAL), VERSAO, _esc(REPO.replace("https://", ""))))
    corpo.append("</div>")
    politica = ("default-src 'none'; style-src 'nonce-{0}'; script-src 'nonce-{0}'; font-src data:; img-src data:; "
                "base-uri 'none'; form-action 'none'").format(nonce)
    return ('<!doctype html>\n<html lang="pt-BR">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            '<meta http-equiv="Content-Security-Policy" content="{}">\n'
            '<meta name="robots" content="noindex">\n'
            "<title>ICS · Revisão de {}</title>\n"
            '<style nonce="{}">\n{}\n{}\n</style>\n</head>\n<body>\n{}\n<script nonce="{}">{}</script>\n</body>\n</html>\n').format(
        politica, _esc(projeto), nonce, _fontes_css(), CSS, "\n".join(corpo), nonce, JS)


def cmd_relatorio(args):
    raiz = os.path.abspath(args.raiz)
    r, mapa, achados, pulados_rev = conferir(raiz)
    if not r["ok"] and not args.forcar:
        imprimir_conferencia(r)
        print("O relatório não foi gerado: corrija os erros acima (ou use --forcar e diga isso ao dono).")
        return 1
    saida = Saida(raiz)
    por_sev = {s: 0 for s in SEVERIDADES}
    por_lente = {"seguranca": 0, "engenharia": 0}
    for a in achados:
        if a.get("veredito") in ("confirmado", "provavel", "depende-de-configuracao"):
            if a.get("severidade") in por_sev:
                por_sev[a["severidade"]] += 1
            if a.get("lente") in por_lente:
                por_lente[a["lente"]] += 1
    grupos = {}
    for p in mapa.get("pulados", []):
        motivo = re.sub(r" \(\d+ KB; limite \d+ KB\)", " (acima do limite)", p.get("motivo", ""))
        motivo = re.sub(r" \(.+\)$", "", motivo) if motivo.startswith("pasta de dependências") else motivo
        grupos[motivo] = grupos.get(motivo, 0) + 1
    no_mapa = set(c for l in mapa.get("lotes", []) for c in l["arquivos"])
    ctx = {"mapa": mapa, "conferencia": r, "achados": achados, "momento": agora(), "forcado": not r["ok"],
           "resumo": ler_opcional(saida.caminho("resumo.md")), "contexto": ler_opcional(saida.caminho("contexto.md")),
           "placar": por_sev, "por_lente": por_lente,
           "pulados_revisor": {c: m for c, m in pulados_rev.items() if c in no_mapa},
           "motivos_fora": sorted(grupos.items(), key=lambda x: -x[1])}
    md = saida.escrever("relatorio.md", relatorio_md(ctx))
    pagina = saida.escrever("relatorio.html", relatorio_html(ctx))
    ondas, painel, _ac, _de, primeiros = agrupar(achados)
    print("ICS · relatório pronto ({})".format(texto_modo(mapa)))
    print("  Placar: " + " · ".join("{} {}".format(por_sev[s], ROTULO_SEV[s].lower()) for s in SEVERIDADES))
    print("  Checar no painel: {}".format(len(painel) + len(perguntas_ao_dono(achados))))
    if not ctx["resumo"]:
        print("  Aviso: falta .ics/resumo.md; o relatório saiu sem o resumo para o dono (escreva e rode de novo).")
    for i, a in enumerate(primeiros, 1):
        print("  {}. {} ({})".format(i, mascarar(a.get("titulo")), local_do(a)))
    print("  " + frase_cobertura(mapa, r["cobertura"]))
    if not r["ok"]:
        print("  Atenção: gerado com --forcar e {} erro(s) na conferência.".format(len(r["erros"])))
    print("  Abra: " + os.path.realpath(pagina))
    print("  Texto: " + os.path.realpath(md))
    return 0


# ---------------------------------------------------------------------------
# Linha de comando
# ---------------------------------------------------------------------------


def criar_parser():
    p = argparse.ArgumentParser(prog="ics.py", description="IPD Code Security · apoio à revisão de código (só lê o "
                                "projeto e só escreve em .ics/).")
    p.add_argument("--versao", action="version", version="IPD Code Security " + VERSAO)
    sub = p.add_subparsers(dest="comando")

    def opcoes_mapa(s):
        s.add_argument("raiz", help="pasta do projeto")
        s.add_argument("--lote-arquivos", type=int, default=40, help="máximo de arquivos por lote (padrão 40)")
        s.add_argument("--lote-linhas", type=int, default=4000, help="máximo de linhas por lote (padrão 4000)")
        s.add_argument("--max-kb", type=float, default=300, help="arquivos maiores ficam de fora (padrão 300 KB)")
        s.add_argument("--com-testes", action="store_true", help="inclui arquivos de teste")

    m = sub.add_parser("mapa", help="prepara a revisão completa ou rápida")
    opcoes_mapa(m)
    m.add_argument("--rapida", action="store_true", help="só portas de entrada, banco, configuração e pontos quentes")
    d = sub.add_parser("diff", help="prepara a revisão só do que mudou")
    opcoes_mapa(d)
    d.add_argument("--base", default=None, help="branch base (padrão: main, master…)")
    c = sub.add_parser("confere", help="confere achados, linhas e cobertura")
    c.add_argument("raiz")
    c.add_argument("--corrigir", action="store_true", help="acerta linhas deslocadas, grafia e segredos à mostra")
    c.add_argument("--estrito", action="store_true", help="avisos também contam como erro")
    r = sub.add_parser("relatorio", help="gera .ics/relatorio.md e .ics/relatorio.html")
    r.add_argument("raiz")
    r.add_argument("--forcar", action="store_true", help="gera mesmo com erros na conferência")
    return p


def main(argv=None):
    configurar_saida()
    if sys.version_info < (3, 9):
        print("ICS: precisa de Python 3.9 ou mais novo.", file=sys.stderr)
        return 2
    parser = criar_parser()
    args = parser.parse_args(argv)
    try:
        if args.comando == "mapa":
            return preparar_revisao(args, "rapida" if args.rapida else "completa")
        if args.comando == "diff":
            return preparar_revisao(args, "diff")
        if args.comando == "confere":
            return cmd_confere(args)
        if args.comando == "relatorio":
            return cmd_relatorio(args)
        parser.print_help()
        return 2
    except Erro as e:
        print("ICS: " + str(e), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
