"""Testes do scripts/ics.py.

Rode da raiz do repositório:  python3 -m unittest discover -s testes -v

Nenhuma chave de verdade fica no repositório: as chaves "falsas com formato real" são montadas na hora.
"""

import base64
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ_REPO = os.path.dirname(AQUI)
SCRIPTS = os.path.join(RAIZ_REPO, "skills", "ipd-code-security", "scripts")
DEMO = os.path.join(RAIZ_REPO, "exemplos", "loja-demo")
sys.path.insert(0, SCRIPTS)

import ics  # noqa: E402


# ---------------------------------------------------------------------------
# Ajudantes
# ---------------------------------------------------------------------------


def aleatorio(semente, tamanho=24):
    """Texto com cara de chave, sempre igual para a mesma semente."""
    bruto = base64.b64encode(hashlib.sha256(semente.encode()).digest()
                             + hashlib.sha256((semente + "2").encode()).digest()).decode()
    return re.sub(r"[^A-Za-z0-9]", "", bruto)[:tamanho]


def chave_stripe():
    return "sk" + "_live_" + aleatorio("stripe")


def jwt_com_papel(papel):
    def b64(dados):
        return base64.urlsafe_b64encode(json.dumps(dados).encode()).decode().rstrip("=")
    return ".".join([b64({"alg": "HS256", "typ": "JWT"}), b64({"iss": "supabase", "role": papel}),
                     aleatorio("assinatura-" + papel, 43)])


def rodar(*args):
    """Roda o ics.py no mesmo processo e devolve (código, saída, erro)."""
    saida, erro = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(erro):
        codigo = ics.main([str(a) for a in args])
    return codigo, saida.getvalue(), erro.getvalue()


def escrever(raiz, rel, texto):
    caminho = os.path.join(raiz, *rel.split("/"))
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8", newline="\n") as f:
        f.write(texto)
    return caminho


def ler(caminho):
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def fotografia(raiz):
    """Hash de cada arquivo do projeto, fora a pasta .ics."""
    fotos = {}
    for atual, pastas, nomes in os.walk(raiz):
        rel_atual = os.path.relpath(atual, raiz)
        if rel_atual == ".ics" or rel_atual.startswith(".ics" + os.sep):
            continue
        for n in nomes:
            caminho = os.path.join(atual, n)
            with open(caminho, "rb") as f:
                fotos[os.path.relpath(caminho, raiz)] = hashlib.sha256(f.read()).hexdigest()
    return fotos


def linha_com(raiz, rel, pedaco):
    """Número (1..n) e texto da primeira linha do arquivo que contém o pedaço."""
    for i, linha in enumerate(ler(os.path.join(raiz, *rel.split("/"))).split("\n"), 1):
        if pedaco in linha:
            return i, linha.strip()
    raise AssertionError("{} não tem {!r}".format(rel, pedaco))


def mapa_de(raiz):
    return json.loads(ler(os.path.join(raiz, ".ics", "mapa.json")))


def gravar_lote(raiz, nome, achados, lidos=None, pulados=None):
    lote = next(l for l in mapa_de(raiz)["lotes"] if l["nome"] == nome)
    dados = {"lote": nome, "arquivos_lidos": lote["arquivos"] if lidos is None else lidos,
             "arquivos_pulados": pulados or [], "achados": achados}
    escrever(raiz, ".ics/achados/{}.json".format(nome), json.dumps(dados, ensure_ascii=False, indent=2))


def tem_git():
    try:
        return subprocess.run(["git", "--version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE).returncode == 0
    except OSError:
        return False


def git(raiz, *args):
    env = dict(os.environ, GIT_AUTHOR_NAME="Teste", GIT_AUTHOR_EMAIL="teste@exemplo.invalid",
               GIT_COMMITTER_NAME="Teste", GIT_COMMITTER_EMAIL="teste@exemplo.invalid", GIT_CONFIG_NOSYSTEM="1")
    comando = ["git", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=" + os.devnull,
               "-c", "init.defaultBranch=main", "-C", raiz] + list(args)
    subprocess.run(comando, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)


class ComPastaTemporaria(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="ics-teste-")
        self.addCleanup(shutil.rmtree, self.tmp, True)


# ---------------------------------------------------------------------------
# Segredos
# ---------------------------------------------------------------------------


class TestSegredos(unittest.TestCase):
    def test_mascara_formatos_conhecidos(self):
        chave = chave_stripe()
        texto = "const stripe = new Stripe('{}')".format(chave)
        mascarado = ics.mascarar(texto)
        self.assertNotIn(chave, mascarado)
        self.assertIn("sk_l…", mascarado)

    def test_mascarar_nunca_devolve_o_valor_inteiro(self):
        valores = [chave_stripe(), jwt_com_papel("service_role"), "AKIA" + aleatorio("aws").upper()[:16]]
        for v in valores:
            self.assertNotIn(v, ics.mascarar("valor: " + v))

    def test_jwt_diz_o_papel(self):
        descricoes = [d for d, _t in ics.achar_segredos("chave = " + jwt_com_papel("service_role"))]
        self.assertIn("JWT com papel service_role", descricoes)
        anon = [d for d, _t in ics.achar_segredos(jwt_com_papel("anon"))]
        self.assertTrue(anon and all(ics.segredo_publico(d) for d in anon))

    def test_senha_em_url(self):
        senha = aleatorio("url")
        texto = "DATABASE_URL=postgres://app:{}@db.exemplo.com:5432/loja".format(senha)
        descricoes = [d for d, _t in ics.achar_segredos(texto)]
        self.assertIn("senha dentro de URL", descricoes)
        self.assertNotIn(senha, ics.mascarar(texto))

    def test_url_de_exemplo_nao_e_segredo(self):
        for texto in ("postgres://usuario:senha@localhost:5432/loja", "mysql://root:root@127.0.0.1/app",
                      "postgres://postgres:postgres@localhost/teste"):
            self.assertEqual(ics.achar_segredos(texto), [], texto)

    def test_atribuicao_estilo_env(self):
        valor = aleatorio("env")
        achados = ics.achar_segredos("PAGAMENTO_API_KEY=" + valor)
        self.assertEqual([d for d, _t in achados], ["valor com nome de segredo"])
        self.assertNotIn(valor, ics.mascarar("PAGAMENTO_API_KEY=" + valor))

    def test_placeholders_e_codigo_nao_sao_segredo(self):
        for linha in ("PAGAMENTO_API_KEY=sua-chave-do-gateway", "API_TOKEN=process.env.TOKEN_REAL",
                      "SECRET_KEY=$(cat /run/secrets/chave)", "JWT_SECRET=troque-isto-em-producao",
                      "SENHA_ADMIN=changeme123", "ACCESS_TOKEN=${{ secrets.ACCESS_TOKEN }}"):
            self.assertEqual(ics.achar_segredos(linha), [], linha)

    def test_atribuicao_com_aspas(self):
        valor = aleatorio("aspas")
        texto = 'const apiKey = "{}";'.format(valor)
        self.assertEqual([d for d, _t in ics.achar_segredos(texto)], ["valor com nome de segredo"])
        self.assertNotIn(valor, ics.mascarar(texto))

    def test_texto_comum_fica_igual(self):
        texto = "const total = itens.reduce((soma, item) => soma + item.preco, 0);"
        self.assertEqual(ics.mascarar(texto), texto)
        self.assertEqual(ics.achar_segredos(texto), [])


# ---------------------------------------------------------------------------
# Classificação e portas de entrada
# ---------------------------------------------------------------------------


class TestClassificar(unittest.TestCase):
    def casos(self, tabela, com_testes=False):
        for caminho, tipo_esperado in tabela:
            tipo, motivo = ics.classificar(caminho, com_testes)
            self.assertEqual(tipo, tipo_esperado, "{} ({})".format(caminho, motivo))
            if tipo is None:
                self.assertTrue(motivo, caminho)

    def test_dentro_da_revisao(self):
        self.casos([
            ("app/api/checkout/route.ts", "codigo"), ("next.config.js", "codigo"), ("lib/cupom.ts", "codigo"),
            ("supabase/migrations/001_inicial.sql", "sql"), (".env.example", "config"), ("Dockerfile", "config"),
            ("package.json", "config"), ("CLAUDE.md", "prompt"), ("prompts/atendente.md", "prompt"),
            (".github/workflows/deploy.yml", "config"),
        ])

    def test_fora_da_revisao(self):
        self.casos([
            ("node_modules/next/index.js", None), (".env", None), (".env.local", None),
            ("package-lock.json", None), ("public/logo.png", None), ("dist/app.min.js", None),
            ("lib/database.types.ts", None), ("README.md", None), ("src/app.test.ts", None),
            ("tests/checkout.spec.ts", None), ("estilos/site.css", None), (".ics/mapa.json", None),
        ])

    def test_env_real_nunca_e_lido(self):
        _tipo, motivo = ics.classificar(".env.production")
        self.assertIn("nunca é lido", motivo)

    def test_com_testes(self):
        self.casos([("src/app.test.ts", "codigo")], com_testes=True)

    def test_pagina_do_navegador_ou_do_servidor(self):
        cliente = ics.detectar_entradas("app/entrar/page.tsx", '// login\n"use client";\nexport default 1', "codigo", True)
        servidor = ics.detectar_entradas("app/page.tsx", "export default async function Page() {}", "codigo", True)
        self.assertEqual([e[0] for e in cliente], ["página no navegador (Next.js)"])
        self.assertEqual([e[0] for e in servidor], ["página no servidor (Next.js)"])

    def test_portas_de_entrada(self):
        rota = [e[0] for e in ics.detectar_entradas("app/api/webhooks/pagamento/route.ts", "export async function POST() {}",
                                                     "codigo", True)]
        self.assertIn("rota de API (Next.js)", rota)
        self.assertIn("webhook", rota)
        acao = [e[0] for e in ics.detectar_entradas("app/acoes.ts", "'use server'\nexport async function salvar() {}",
                                                     "codigo", True)]
        self.assertIn("server action (Next.js)", acao)


# ---------------------------------------------------------------------------
# Alertas automáticos
# ---------------------------------------------------------------------------


class TestAlertasNext(unittest.TestCase):
    def test_cve_do_middleware(self):
        alertas = ics.alertas_next("14.2.3", "package.json", True, True)
        self.assertEqual([n for n, _t in alertas], ["alto"])
        texto = alertas[0][1]
        self.assertIn("CVE-2025-29927", texto)
        self.assertIn("14.2.25", texto)
        self.assertIn("sem lockfile", texto)

    def test_versoes_corrigidas_ficam_quietas(self):
        for versao in ("14.2.25", "13.5.9", "12.3.5", "15.5.10", "16.0.11", "16.1.5"):
            self.assertEqual(ics.alertas_next(versao, "lockfile", True, True), [], versao)

    def test_cve_dos_server_components(self):
        alertas = ics.alertas_next("15.1.0", "lockfile", False, True)
        self.assertEqual(alertas[0][0], "critico")
        self.assertIn("CVE-2025-55182", alertas[0][1])

    def test_correcoes_seguintes(self):
        alertas = ics.alertas_next("15.1.10", "lockfile", False, True)
        self.assertEqual([n for n, _t in alertas], ["medio"])
        self.assertIn("15.1.12", alertas[0][1])

    def test_sem_app_router_nao_avisa_server_components(self):
        self.assertEqual(ics.alertas_next("15.1.0", "lockfile", False, False), [])

    def test_versao_desconhecida(self):
        self.assertEqual(ics.alertas_next("latest", "package.json", True, True)[0][0], "info")

    def test_react_server_dom(self):
        self.assertEqual(ics.alertas_react({"react-server-dom-webpack": "19.1.0"})[0][0], "critico")
        self.assertEqual(ics.alertas_react({"react-server-dom-webpack": "19.1.2"}), [])


class TestAlertasBanco(ComPastaTemporaria):
    def alertas(self, *sqls):
        nomes = []
        for i, sql in enumerate(sqls, 1):
            rel = "supabase/migrations/{:03d}.sql".format(i)
            escrever(self.tmp, rel, sql)
            nomes.append(rel)
        return ics.alertas_banco(self.tmp, nomes)

    def test_tabela_sem_rls(self):
        alertas = self.alertas("create table public.clientes (id uuid primary key);")
        self.assertEqual(alertas[0][0], "alto")
        self.assertIn("public.clientes", alertas[0][1])

    def test_rls_ligado_em_outra_migration(self):
        self.assertEqual(self.alertas('create table "Pedidos" (id int);',
                                      'alter table public."Pedidos" enable row level security;'), [])

    def test_comentario_nao_liga_rls(self):
        alertas = self.alertas("create table clientes (id int);\n-- alter table clientes enable row level security;")
        self.assertTrue(any("public.clientes" in t for _n, t in alertas))

    def test_tabela_apagada_nao_conta(self):
        self.assertEqual(self.alertas("create table rascunho (id int);", "drop table if exists rascunho;"), [])

    def test_policies_abertas(self):
        alertas = self.alertas(
            "create table avaliacoes (id int);\nalter table avaliacoes enable row level security;\n"
            'create policy "todos leem" on avaliacoes for select using (true);\n'
            'create policy "todos gravam" on avaliacoes for insert to anon, authenticated with check (true);')
        niveis = sorted(n for n, _t in alertas)
        self.assertEqual(niveis, ["info", "medio"])
        insert = [t for n, t in alertas if n == "medio"][0]
        self.assertIn("anon, authenticated", insert)


class TestAlertasEnv(ComPastaTemporaria):
    def test_variavel_publica_com_nome_de_segredo(self):
        escrever(self.tmp, ".env.example", "NEXT_PUBLIC_SUPABASE_SERVICE_ROLE_KEY=sua-chave-aqui\n")
        alertas = ics.alertas_env(self.tmp, [".env.example"], "pasta", None,
                                  {"VITE_MAPBOX_TOKEN": {"src/mapa.ts"}})
        niveis = {n: t for n, t in alertas}
        self.assertIn("NEXT_PUBLIC_SUPABASE_SERVICE_ROLE_KEY", niveis["alto"])
        self.assertIn("VITE_MAPBOX_TOKEN", niveis["medio"])

    def test_env_no_git(self):
        valor = aleatorio("env")
        escrever(self.tmp, ".env", "PAGAMENTO_API_KEY={}\n".format(valor))
        no_git = ics.alertas_env(self.tmp, [".env"], "git", {".env"})
        self.assertEqual(no_git[0][0], "alto")
        self.assertIn("PAGAMENTO_API_KEY", no_git[0][1])
        self.assertNotIn(valor, no_git[0][1])
        fora_do_ignore = ics.alertas_env(self.tmp, [".env"], "git", set())
        self.assertEqual(fora_do_ignore[0][0], "medio")


# ---------------------------------------------------------------------------
# Utilidades do relatório
# ---------------------------------------------------------------------------


class TestUtilidades(unittest.TestCase):
    def test_prompt_de_correcao(self):
        base = {"arquivo": "app/api/x/route.ts", "linha": 22, "titulo": "Preço vem do navegador.",
                "explicacao": "Explicação.", "correcao": "Correção.", "categoria": "confianca-no-navegador"}
        self.assertIn("(linha 22)", ics.prompt_do(base))
        self.assertIn("(linhas 22 a 25)", ics.prompt_do(dict(base, linha_fim=25)))
        self.assertIn("trocar a chave", ics.prompt_do(dict(base, categoria="segredo-exposto")))
        self.assertIn("migration", ics.prompt_do(dict(base, arquivo="supabase/migrations/1.sql")))
        self.assertNotIn(chave_stripe(), ics.prompt_do(dict(base, explicacao="Chave " + chave_stripe())))

    def test_lotes_comecam_pela_raiz(self):
        arquivos = [{"caminho": c, "linhas": 10, "pontuacao": 0}
                    for c in ("app/x/a.ts", "package.json", "supabase/m/m.sql", "tsconfig.json")]
        lotes = ics.montar_lotes(arquivos, 2, 10000)
        lote_de = {c: l["nome"] for l in lotes for c in l["arquivos"]}
        self.assertEqual(lote_de["package.json"], lote_de["tsconfig.json"])
        self.assertEqual(sum(len(l["arquivos"]) for l in lotes), 4)

    def test_perguntas_ao_dono(self):
        base = {"severidade": "alto", "lente": "seguranca", "id": "L01-01"}
        com = dict(base, veredito="provavel", prova={"depende_de": "A variável está preenchida na Vercel?"})
        self.assertEqual(ics.perguntas_ao_dono([com]), [com])
        self.assertEqual(ics.perguntas_ao_dono([dict(base, veredito="provavel", prova={})]), [])
        self.assertEqual(ics.perguntas_ao_dono([dict(com, veredito="falso-positivo")]), [])
        self.assertEqual(ics.perguntas_ao_dono([dict(com, veredito="depende-de-configuracao")]), [])

    def test_frase_de_cobertura(self):
        cob = {"lidos": 10, "no_mapa": 10, "fora_da_revisao": 0, "fora_rapida": 0}
        self.assertIn("nada do projeto ficou de fora", ics.frase_cobertura({"modo": "completa"}, cob))
        self.assertIn("deixou 3 de fora", ics.frase_cobertura({"modo": "completa"}, dict(cob, fora_da_revisao=3)))
        self.assertIn("Revisão rápida", ics.frase_cobertura({"modo": "rapida"}, cob))

    def test_lotes(self):
        arquivos = [{"caminho": "lib/{}.ts".format(i), "linhas": 10, "pontuacao": i} for i in range(5)]
        arquivos.append({"caminho": "lib/enorme.ts", "linhas": 5000, "pontuacao": 0})
        lotes = ics.montar_lotes(arquivos, 2, 4000)
        self.assertEqual(sorted(len(l["arquivos"]) for l in lotes), [1, 1, 2, 2])
        self.assertTrue(all(a["lote"] for a in arquivos))
        self.assertEqual(lotes[0]["pontuacao"], 4)
        self.assertEqual([l["nome"] for l in lotes], ["lote-01", "lote-02", "lote-03", "lote-04"])

    def test_markdown_simples_escapa_html(self):
        html = ics.md_simples("<img src=x onerror=alert(1)>\n\n- usa `a<b` e **forte**")
        self.assertNotIn("<img", html)
        self.assertIn("&lt;img", html)
        self.assertIn("<code>a&lt;b</code>", html)
        self.assertIn("<strong>forte</strong>", html)

    def test_cartao_escapa_tudo(self):
        a = {"id": 'L01"><x', "titulo": '"><img src=x onerror=alert(1)>', "lente": "seguranca", "categoria": "xss",
             "severidade": "alto", "veredito": "provavel", "arquivo": "a.ts", "linha": 1, "trecho": "</code><script>",
             "explicacao": "<b>", "correcao": "<i>", "prova": {"quem_dispara": "<u>"}}
        cartao = ics.card_html(a, 1)
        for proibido in ("<img", "<script", "<b>", "<i>", "<u>", '"><x'):
            self.assertNotIn(proibido, cartao)


# ---------------------------------------------------------------------------
# Projeto pequeno: mapa, conferência e relatório
# ---------------------------------------------------------------------------

ROTA = "\n".join([
    'import { banco } from "@/lib/banco";',
    "",
    "export async function GET(req: Request) {",
    "  const url = new URL(req.url);",
    '  const id = url.searchParams.get("id");',
    "  // busca o pedido",
    "  const pedido = await banco.pedidos.buscar(id);",
    "  return Response.json(pedido);",
    "}",
    "",
    "export async function POST(req: Request) {",
    "  const corpo = await req.json();",
    "  const total = corpo.preco * corpo.quantidade;",
    "  await banco.pedidos.criar({ total });",
    "  return Response.json({ ok: true });",
    "}",
]) + "\n"


def achado(**mudar):
    a = {"id": "L01-01", "titulo": "Total do pedido vem do navegador", "lente": "seguranca",
         "categoria": "confianca-no-navegador", "severidade": "critico", "veredito": "confirmado",
         "arquivo": "app/api/pedidos/route.ts", "linha": 13, "trecho": "const total = corpo.preco * corpo.quantidade;",
         "explicacao": "O preço vem do corpo da requisição.",
         "prova": {"quem_dispara": "Qualquer visitante, com um POST.", "caminho": "route.ts:12 → route.ts:14",
                   "travas_verificadas": "Nenhuma validação no caminho.", "impacto_negocio": "Compra pelo preço que quiser."},
         "correcao": "Buscar o preço no banco pelo id do produto."}
    a.update(mudar)
    return a


class ProjetoPequeno(ComPastaTemporaria):
    def setUp(self):
        super().setUp()
        self.raiz = os.path.join(self.tmp, "pedidos")
        escrever(self.raiz, "app/api/pedidos/route.ts", ROTA)
        escrever(self.raiz, "lib/banco.ts", "export const banco = {} as any;\n")
        escrever(self.raiz, "package.json", json.dumps({"name": "pedidos", "dependencies": {"next": "14.2.25"}}))
        codigo, saida, erro = rodar("mapa", self.raiz)
        self.assertEqual(codigo, 0, erro)
        self.assertIn("mapa pronto", saida)
        self.assertEqual([l["nome"] for l in mapa_de(self.raiz)["lotes"]], ["lote-01"])
        escrever(self.raiz, ".ics/contexto.md", "API de pedidos de uma loja.\n")
        escrever(self.raiz, ".ics/resumo.md", "Hoje qualquer pessoa escolhe o preço que paga.\n")

    def conferir(self, *achados, **kw):
        gravar_lote(self.raiz, "lote-01", list(achados), lidos=kw.get("lidos"), pulados=kw.get("pulados"))
        r, _m, _a, _p = ics.conferir(self.raiz, corrigir=kw.get("corrigir", False), gravar=False)
        return r

    def assertErro(self, r, pedaco):
        self.assertTrue(any(pedaco in e for e in r["erros"]), "esperava {!r} em {}".format(pedaco, r["erros"]))


class TestConferencia(ProjetoPequeno):
    def test_achado_certo_passa(self):
        r = self.conferir(achado())
        self.assertTrue(r["ok"], r["erros"])
        self.assertEqual(r["avisos"], [])
        self.assertEqual(r["cobertura"]["lidos"], 3)
        self.assertEqual(r["por_severidade"]["critico"], 1)

    def test_falta_o_resultado_do_lote(self):
        r, _m, _a, _p = ics.conferir(self.raiz, gravar=False)
        self.assertErro(r, "falta o resultado")

    def test_json_invalido(self):
        escrever(self.raiz, ".ics/achados/lote-01.json", "{")
        r, _m, _a, _p = ics.conferir(self.raiz, gravar=False)
        self.assertErro(r, "JSON inválido")

    def test_linha_deslocada_e_corrigida(self):
        r = self.conferir(achado(linha=2))
        self.assertErro(r, "não está perto da linha 2, mas aparece na linha 13")
        r = self.conferir(achado(linha=2), corrigir=True)
        self.assertTrue(r["ok"], r["erros"])
        self.assertIn("linha 2 → 13", " ".join(r["corrigidos"]))
        gravado = json.loads(ler(os.path.join(self.raiz, ".ics", "achados", "lote-01.json")))
        self.assertEqual(gravado["achados"][0]["linha"], 13)

    def test_trecho_inventado(self):
        self.assertErro(self.conferir(achado(trecho="const total = calcularTotal(carrinho);")), "não foi encontrado")

    def test_linha_fora_do_arquivo(self):
        self.assertErro(self.conferir(achado(linha=99)), "linha 99 fora do arquivo")

    def test_arquivo_fora_do_projeto(self):
        self.assertErro(self.conferir(achado(arquivo="../fora.ts")), "não existe no projeto")

    def test_critico_sem_prova(self):
        self.assertErro(self.conferir(achado(prova={})), "sem prova completa")

    def test_medio_sem_prova_passa(self):
        r = self.conferir(achado(severidade="medio", prova={}))
        self.assertTrue(r["ok"], r["erros"])

    def test_valor_que_nao_existe(self):
        self.assertErro(self.conferir(achado(severidade="gravissimo")), 'severidade "gravissimo" não existe')

    def test_grafia_com_acento_e_normalizada(self):
        a = achado(severidade="Crítico", lente="Segurança", veredito="Depende de configuração",
                   prova={"depende_de": "A rota fica atrás de login no painel da Vercel?"})
        r = self.conferir(a, corrigir=True)
        self.assertTrue(r["ok"], r["erros"])
        gravado = json.loads(ler(os.path.join(self.raiz, ".ics", "achados", "lote-01.json")))["achados"][0]
        self.assertEqual((gravado["severidade"], gravado["lente"], gravado["veredito"]),
                         ("critico", "seguranca", "depende-de-configuracao"))

    def test_depende_de_configuracao_sem_pergunta(self):
        self.assertErro(self.conferir(achado(veredito="depende-de-configuracao", prova={})), "sem prova.depende_de")

    def test_duplicado_sem_original(self):
        self.assertErro(self.conferir(achado(veredito="duplicado")), "duplicado sem duplicado_de")

    def test_id_repetido(self):
        self.assertErro(self.conferir(achado(), achado(severidade="baixo")), "id repetido")

    def test_arquivo_sem_leitura(self):
        lidos = ["app/api/pedidos/route.ts", "package.json"]
        self.assertErro(self.conferir(achado(), lidos=lidos), "lib/banco.ts não foi lido nem pulado")
        r = self.conferir(achado(), lidos=lidos, pulados=[{"arquivo": "lib/banco.ts", "motivo": ""}])
        self.assertErro(r, "foi pulado sem motivo")
        r = self.conferir(achado(), lidos=lidos, pulados=[{"arquivo": "lib/banco.ts", "motivo": "só exporta um objeto"}])
        self.assertTrue(r["ok"], r["erros"])
        self.assertEqual(r["cobertura"]["pulados_pelo_revisor"], 1)

    def test_segredo_inteiro_vira_erro_e_e_mascarado(self):
        chave = chave_stripe()
        r = self.conferir(achado(explicacao="A chave {} está no código.".format(chave)))
        self.assertErro(r, "segredo inteiro em explicacao")
        self.assertNotIn(chave, json.dumps(r, ensure_ascii=False))
        r = self.conferir(achado(explicacao="A chave {} está no código.".format(chave)), corrigir=True)
        self.assertTrue(r["ok"], r["erros"])
        self.assertNotIn(chave, ler(os.path.join(self.raiz, ".ics", "achados", "lote-01.json")))

    def test_chave_publica_nao_e_erro(self):
        r = self.conferir(achado(explicacao="A chave anon {} vai ao navegador por desenho.".format(jwt_com_papel("anon"))))
        self.assertTrue(r["ok"], r["erros"])


class TestRelatorio(ProjetoPequeno):
    def gerar(self, *achados, forcar=False):
        gravar_lote(self.raiz, "lote-01", list(achados))
        args = ["relatorio", self.raiz] + (["--forcar"] if forcar else [])
        return rodar(*args)

    def test_relatorio_completo(self):
        xss = achado(id="L01-02", titulo="Comentário vira <script>alert(1)</script>", severidade="medio",
                     lente="seguranca", categoria="xss", prova={}, linha=8, trecho="return Response.json(pedido);")
        falso = achado(id="L01-03", titulo="Parece injeção, mas não é", severidade="baixo", veredito="falso-positivo",
                       prova={}, linha=5, trecho='const id = url.searchParams.get("id");')
        codigo, saida, erro = self.gerar(achado(), xss, falso)
        self.assertEqual(codigo, 0, saida + erro)
        pagina = os.path.join(self.raiz, ".ics", "relatorio.html")
        self.assertIn("Abra: " + os.path.realpath(pagina), saida)
        self.assertIn("1 crítico", saida)
        html = ler(pagina)
        self.assertEqual(html.count("<script"), 1)
        self.assertIn("Comentário vira &lt;script&gt;alert(1)&lt;/script&gt;", html)
        politica = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', html).group(1)
        nonce = re.search(r"'nonce-([^']+)'", politica).group(1)
        self.assertIn("default-src 'none'", politica)
        self.assertIn('<style nonce="{}">'.format(nonce), html)
        self.assertIn('<script nonce="{}">'.format(nonce), html)
        self.assertIsNone(re.search(r"""(src|href)\s*=\s*["']?(https?:)?//""", html))
        self.assertIn("Descartados pelo revisor", html)
        md = ler(os.path.join(self.raiz, ".ics", "relatorio.md"))
        self.assertIn("## Resumo para o dono", md)
        self.assertIn("qualquer pessoa escolhe o preço", md)
        self.assertIn("## Descartados pelo revisor", md)

    def test_relatorio_nao_sai_com_erro(self):
        codigo, saida, _erro = self.gerar(achado(prova={}))
        self.assertEqual(codigo, 1)
        self.assertIn("O relatório não foi gerado", saida)
        self.assertFalse(os.path.exists(os.path.join(self.raiz, ".ics", "relatorio.html")))
        codigo, _saida, _erro = self.gerar(achado(prova={}), forcar=True)
        self.assertEqual(codigo, 0)
        self.assertIn("aviso-forcado", ler(os.path.join(self.raiz, ".ics", "relatorio.html")))

    def test_segredo_nao_chega_ao_relatorio(self):
        chave = chave_stripe()
        codigo, _s, _e = self.gerar(achado(correcao="Troque a chave {} no provedor.".format(chave)), forcar=True)
        self.assertEqual(codigo, 0)
        for nome in ("relatorio.html", "relatorio.md"):
            self.assertNotIn(chave, ler(os.path.join(self.raiz, ".ics", nome)))


# ---------------------------------------------------------------------------
# Pasta .ics: escreve só lá dentro
# ---------------------------------------------------------------------------


class TestSaida(ComPastaTemporaria):
    def test_nao_escreve_fora_da_pasta(self):
        raiz = os.path.join(self.tmp, "projeto")
        os.makedirs(raiz)
        saida = ics.Saida(raiz)
        saida.preparar()
        with self.assertRaises(ics.Erro):
            saida.escrever("../nova/fora.txt", "x")
        self.assertFalse(os.path.exists(os.path.join(raiz, "nova")))

    def test_ics_como_link_e_recusado(self):
        raiz = os.path.join(self.tmp, "projeto")
        fora = os.path.join(self.tmp, "fora")
        os.makedirs(raiz)
        os.makedirs(fora)
        escrever(raiz, "app.js", "console.log(1)\n")
        try:
            os.symlink(fora, os.path.join(raiz, ".ics"))
        except (OSError, NotImplementedError):
            self.skipTest("sem permissão para criar link simbólico")
        codigo, _saida, erro = rodar("mapa", raiz)
        self.assertEqual(codigo, 2)
        self.assertIn("link simbólico", erro)
        self.assertEqual(os.listdir(fora), [])

    def test_revisao_anterior_e_guardada(self):
        raiz = os.path.join(self.tmp, "projeto")
        escrever(raiz, "app.js", "console.log(1)\n")
        self.assertEqual(rodar("mapa", raiz)[0], 0)
        escrever(raiz, ".ics/contexto.md", "contexto\n")
        escrever(raiz, ".ics/achados/lote-01.json", "{}")
        codigo, saida, _erro = rodar("mapa", raiz)
        self.assertEqual(codigo, 0)
        self.assertIn("Revisão anterior guardada", saida)
        anteriores = os.path.join(raiz, ".ics", "anteriores")
        guardada = os.path.join(anteriores, os.listdir(anteriores)[0])
        self.assertTrue(os.path.isfile(os.path.join(guardada, "mapa.json")))
        self.assertTrue(os.path.isfile(os.path.join(guardada, "achados", "lote-01.json")))
        self.assertTrue(os.path.isfile(os.path.join(guardada, "contexto.md")))
        self.assertTrue(os.path.isfile(os.path.join(raiz, ".ics", "contexto.md")))
        self.assertEqual(os.listdir(os.path.join(raiz, ".ics", "achados")), [])
        self.assertEqual(ler(os.path.join(raiz, ".ics", ".gitignore")).strip().splitlines()[-1], "*")


# ---------------------------------------------------------------------------
# Loja de exemplo, do mapa ao relatório
# ---------------------------------------------------------------------------


class TestLojaDemo(ComPastaTemporaria):
    def setUp(self):
        super().setUp()
        self.raiz = os.path.join(self.tmp, "loja")
        shutil.copytree(DEMO, self.raiz)
        os.remove(os.path.join(self.raiz, "README.md"))
        self.antes = fotografia(self.raiz)

    def test_mapa_e_alertas(self):
        codigo, saida, erro = rodar("mapa", self.raiz)
        self.assertEqual(codigo, 0, erro)
        self.assertIn("Stack: Next.js 14.2.3, Supabase, Postgres direto", saida)
        mapa = mapa_de(self.raiz)
        self.assertEqual(len(mapa["arquivos"]), len(self.antes))
        self.assertEqual(mapa["pulados"], [])
        alertas = [(a["nivel"], a["texto"]) for a in mapa["alertas"]]

        def tem(nivel, pedaco):
            return any(n == nivel and pedaco in t for n, t in alertas)

        self.assertTrue(tem("alto", "CVE-2025-29927"))
        self.assertTrue(tem("alto", "NEXT_PUBLIC_SUPABASE_SERVICE_ROLE_KEY"))
        self.assertTrue(tem("alto", "public.clientes"))
        self.assertTrue(tem("medio", "public.avaliacoes"))
        self.assertTrue(tem("info", "Leitura aberta"))
        self.assertFalse(any("DATABASE_URL" in t or "senha" in t for _n, t in alertas))
        entradas = {a["caminho"]: a["entradas"] for a in mapa["arquivos"]}
        self.assertIn("página no navegador (Next.js)", entradas["app/entrar/page.tsx"])
        self.assertIn("webhook", entradas["app/api/webhooks/pagamento/route.ts"])
        self.assertIn("middleware", entradas["middleware.ts"])
        self.assertEqual(fotografia(self.raiz), self.antes, "o mapa mexeu em arquivo do projeto")

    def test_do_mapa_ao_relatorio(self):
        self.assertEqual(rodar("mapa", self.raiz)[0], 0)
        mapa = mapa_de(self.raiz)
        lote_de = {c: l["nome"] for l in mapa["lotes"] for c in l["arquivos"]}

        def novo(arquivo, pedaco, **campos):
            n, trecho = linha_com(self.raiz, arquivo, pedaco)
            return dict(campos, arquivo=arquivo, linha=n, trecho=trecho)

        prova = {"quem_dispara": "Qualquer visitante.", "caminho": "Do navegador até a gravação, sem checagem.",
                 "travas_verificadas": "Nenhuma no caminho.", "impacto_negocio": "Perde dinheiro ou dado."}
        n_env, _t = linha_com(self.raiz, ".env.example", "NEXT_PUBLIC_SUPABASE_SERVICE_ROLE_KEY")
        lista = [
            novo("app/api/checkout/route.ts", "item.precoCentavos * item.quantidade", titulo="Preço vem do navegador",
                 lente="seguranca", categoria="confianca-no-navegador", severidade="critico", veredito="confirmado",
                 prova=prova, encadeia_com=["SERVICO"], explicacao="O total usa o preço enviado pelo navegador.",
                 correcao="Buscar o preço no banco."),
            novo("lib/supabase-browser.ts", "NEXT_PUBLIC_SUPABASE_SERVICE_ROLE_KEY", titulo="Chave mestra vai ao navegador",
                 lente="seguranca", categoria="segredo-exposto", severidade="critico", veredito="confirmado",
                 prova=prova, tambem_em=[".env.example:{}".format(n_env)], explicacao="A service role fica pública.",
                 correcao="Usar a chave anon no navegador e trocar a service role."),
            novo("components/Avaliacoes.tsx", "__html: a.comentario", titulo="Comentário vira <script> na página",
                 lente="seguranca", categoria="xss", severidade="alto", veredito="provavel",
                 prova=dict(prova, depende_de="A tabela avaliacoes aceita gravação sem login no painel?"),
                 explicacao="O comentário entra como HTML.", correcao="Renderizar como texto."),
            novo("supabase/migrations/20261201000000_inicial.sql", "alter table public.cupons enable row level security",
                 titulo="Cupons sem policy", lente="seguranca", categoria="banco-aberto", severidade="medio",
                 veredito="depende-de-configuracao", prova={"depende_de": "Existe policy de cupons criada no painel?"},
                 explicacao="Sem policy, ninguém lê; confira se o painel tem outra regra.", correcao="Criar policy."),
            novo("app/page.tsx", ".range(inicio, fim)", titulo="Página mostra um produto a mais", lente="engenharia",
                 categoria="logica", severidade="baixo", veredito="confirmado",
                 explicacao="O range do Supabase inclui o fim.", correcao="Usar fim - 1."),
            novo("app/produtos/[slug]/page.tsx", "replace(/</g", titulo="JSON-LD com HTML", lente="seguranca",
                 categoria="xss", severidade="medio", veredito="falso-positivo",
                 explicacao="O < é trocado por \\u003c antes de entrar na página.", correcao="Nada a fazer."),
        ]
        por_lote = {}
        for a in lista:
            lote = lote_de[a["arquivo"]]
            a["id"] = "L{}-{:02d}".format(lote[-2:], len(por_lote.get(lote, [])) + 1)
            por_lote.setdefault(lote, []).append(a)
        servico = lista[1]["id"]
        lista[0]["encadeia_com"] = [servico]
        for lote in mapa["lotes"]:
            gravar_lote(self.raiz, lote["nome"], por_lote.get(lote["nome"], []))
        escrever(self.raiz, ".ics/contexto.md", "Loja online de café.\n")
        escrever(self.raiz, ".ics/resumo.md", "Hoje dá para comprar pelo preço que quiser.\n")

        codigo, saida, _erro = rodar("confere", self.raiz)
        self.assertEqual(codigo, 0, saida)
        self.assertIn("0 erro(s), 0 aviso(s)", saida)
        conferencia = json.loads(ler(os.path.join(self.raiz, ".ics", "conferencia.json")))
        self.assertEqual(conferencia["cobertura"]["lidos"], len(self.antes))
        self.assertEqual(conferencia["ativos"], 5)

        codigo, saida, _erro = rodar("relatorio", self.raiz)
        self.assertEqual(codigo, 0, saida)
        self.assertIn("Placar: 2 crítico · 1 alto · 1 médio · 1 baixo · 0 info", saida)
        self.assertIn("Checar no painel: 2", saida)
        self.assertNotIn("falta .ics/resumo.md", saida)
        texto = ler(os.path.join(self.raiz, ".ics", "relatorio.md"))
        self.assertIn("**Perguntas de achados acima**", texto)
        self.assertIn("A tabela avaliacoes aceita gravação sem login no painel?", texto)
        html = ler(os.path.join(self.raiz, ".ics", "relatorio.html"))
        self.assertIn('<ul class="perguntas">', html)
        self.assertIn("Revisão de <span class=\"verde\">loja</span>", html)
        self.assertIn("Comentário vira &lt;script&gt; na página", html)
        self.assertEqual(html.count("<script"), 1)
        self.assertEqual(fotografia(self.raiz), self.antes, "a ICS mexeu em arquivo do projeto")


# ---------------------------------------------------------------------------
# Modo diff
# ---------------------------------------------------------------------------

ROTA_ADMIN = "\n".join([
    'import { criarCliente } from "@/lib/supabase";',
    "",
    "export async function GET() {",
    "  const supabase = criarCliente();",
    "  const { data: { user } } = await supabase.auth.getUser();",
    '  if (!user) return new Response("Faça login", { status: 401 });',
    '  const { data } = await supabase.from("pedidos").select("*");',
    "  return Response.json(data);",
    "}",
]) + "\n"


@unittest.skipUnless(tem_git(), "git não está instalado")
class TestDiff(ComPastaTemporaria):
    def setUp(self):
        super().setUp()
        self.raiz = os.path.join(self.tmp, "app")
        escrever(self.raiz, "app/api/admin/route.ts", ROTA_ADMIN)
        escrever(self.raiz, "middleware.ts", "export function middleware() {}\n")
        escrever(self.raiz, "lib/supabase.ts", "export function criarCliente() { return {} as any; }\n")
        escrever(self.raiz, "package.json", json.dumps({"dependencies": {"next": "14.2.25"}}, indent=2) + "\n")
        git(self.raiz, "init", "-q")
        git(self.raiz, "checkout", "-q", "-b", "main")
        git(self.raiz, "add", "-A")
        git(self.raiz, "commit", "-q", "-m", "inicio")

    def test_nada_mudou(self):
        codigo, saida, _erro = rodar("diff", self.raiz)
        self.assertEqual(codigo, 0)
        self.assertIn("nada mudou", saida)
        self.assertFalse(os.path.exists(os.path.join(self.raiz, ".ics")))

    def test_mudancas_da_branch(self):
        git(self.raiz, "checkout", "-q", "-b", "nova-funcao")
        sem_login = "\n".join(l for l in ROTA_ADMIN.split("\n") if "getUser" not in l and "!user" not in l)
        escrever(self.raiz, "app/api/admin/route.ts", sem_login)
        os.remove(os.path.join(self.raiz, "middleware.ts"))
        git(self.raiz, "add", "-A")
        git(self.raiz, "commit", "-q", "-m", "simplifica")
        escrever(self.raiz, "package.json",
                 json.dumps({"dependencies": {"next": "14.2.25", "left-padx": "1.0.0"}}, indent=2) + "\n")
        escrever(self.raiz, "app/api/novo/route.ts", "export async function POST() { return Response.json({}); }\n")

        codigo, saida, erro = rodar("diff", self.raiz)
        self.assertEqual(codigo, 0, erro)
        self.assertIn("revisão do que mudou desde main", saida)
        mapa = mapa_de(self.raiz)
        self.assertEqual(mapa["modo"], "diff")
        self.assertEqual(mapa["removidos"], ["middleware.ts"])
        caminhos = {a["caminho"]: a for a in mapa["arquivos"]}
        self.assertEqual(sorted(caminhos), ["app/api/admin/route.ts", "app/api/novo/route.ts", "package.json"])
        self.assertEqual(caminhos["app/api/novo/route.ts"]["mudancas"], "arquivo novo")
        alertas = [(a["nivel"], a["texto"]) for a in mapa["alertas"]]
        self.assertTrue(any(n == "medio" and "parecem checagem" in t and "getUser" in t for n, t in alertas), alertas)
        self.assertTrue(any(n == "alto" and "Arquivos apagados: middleware.ts" in t for n, t in alertas), alertas)
        self.assertTrue(any("left-padx@1.0.0" in t for _n, t in alertas), alertas)
        lote = ler(os.path.join(self.raiz, ".ics", "lotes", "lote-01.txt"))
        self.assertIn("# mudou: app/api/novo/route.ts (arquivo novo)", lote)

    def test_sem_git(self):
        pasta = os.path.join(self.tmp, "sem-git")
        escrever(pasta, "app.js", "console.log(1)\n")
        codigo, _saida, erro = rodar("diff", pasta)
        self.assertEqual(codigo, 2)
        self.assertIn("precisa de um repositório git", erro)


# ---------------------------------------------------------------------------
# Linha de comando
# ---------------------------------------------------------------------------


class TestLinhaDeComando(unittest.TestCase):
    def test_versao_isolada(self):
        r = subprocess.run([sys.executable, "-I", os.path.join(SCRIPTS, "ics.py"), "--versao"],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.decode().strip(), "IPD Code Security " + ics.VERSAO)

    def test_sem_comando_mostra_ajuda(self):
        codigo, saida, _erro = rodar()
        self.assertEqual(codigo, 2)
        self.assertIn("mapa", saida)

    def test_pasta_que_nao_existe(self):
        codigo, _saida, erro = rodar("mapa", os.path.join(tempfile.gettempdir(), "ics-nao-existe-" + aleatorio("x", 8)))
        self.assertEqual(codigo, 2)
        self.assertIn("pasta não encontrada", erro)


if __name__ == "__main__":
    unittest.main()
