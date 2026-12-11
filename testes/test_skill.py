"""Confere a skill e o repositório: formato de skill, coerência entre arquivos, instalador e higiene.

Rode da raiz do repositório:  python3 -m unittest discover -s testes -v
"""

import http.server
import inspect
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import threading
import unittest
import zipfile

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ_REPO = os.path.dirname(AQUI)
SKILL = os.path.join(RAIZ_REPO, "skills", "ipd-code-security")
sys.path.insert(0, os.path.join(SKILL, "scripts"))

import ics  # noqa: E402

PASTAS_FORA = {".git", "__pycache__", ".ics", "node_modules"}
EXTENSOES_BINARIAS = {".png", ".woff2", ".gif", ".jpg", ".jpeg", ".webp", ".ico"}
TEXTOS_COM_LINKS = ("README.md", "PROMPT.md", "CONTRIBUTING.md", "CREDITOS.md", "docs/guia-do-encontro.md",
                    "docs/vindo-do-ocr-e-bughunter.md", "docs/gabarito-loja-demo.md", "exemplos/loja-demo/README.md")


def ler(*partes):
    with open(os.path.join(*partes), encoding="utf-8") as f:
        return f.read()


def ancoras(caminho):
    """Âncoras que o GitHub gera para os títulos de um Markdown (minúsculas, sem pontuação, espaço vira hífen)."""
    with open(caminho, encoding="utf-8") as f:
        titulos = re.findall(r"^#{1,6} (.+?)\s*$", f.read(), re.M)
    return {re.sub(r"[^\w\- ]", "", t.lower()).replace(" ", "-") for t in titulos}


def frontmatter(texto):
    m = re.match(r"^---\n(.*?)\n---\n", texto, re.S)
    if not m:
        raise AssertionError("sem frontmatter")
    campos = {}
    for linha in m.group(1).split("\n"):
        if linha.strip():
            chave, _, valor = linha.partition(":")
            campos[chave.strip()] = valor.strip()
    return campos, texto[m.end():]


def arquivos_de_texto():
    for atual, pastas, nomes in os.walk(RAIZ_REPO):
        pastas[:] = sorted(p for p in pastas if p not in PASTAS_FORA)
        for nome in sorted(nomes):
            if os.path.splitext(nome)[1].lower() in EXTENSOES_BINARIAS:
                continue
            caminho = os.path.join(atual, nome)
            try:
                with open(caminho, encoding="utf-8") as f:
                    yield os.path.relpath(caminho, RAIZ_REPO), f.read()
            except UnicodeDecodeError:
                continue


class TestFormatoDaSkill(unittest.TestCase):
    def test_frontmatter(self):
        campos, corpo = frontmatter(ler(SKILL, "SKILL.md"))
        self.assertEqual(campos["name"], os.path.basename(SKILL))
        self.assertRegex(campos["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(campos["name"]), 64)
        self.assertTrue(100 <= len(campos["description"]) <= 500, len(campos["description"]))
        self.assertLessEqual(len(campos.get("example-prompt", "")), 1000)
        self.assertLess(len(corpo.split("\n")), 500)

    def test_referencias_existem_e_nenhuma_sobra(self):
        texto = ler(SKILL, "SKILL.md")
        existentes = set(os.listdir(os.path.join(SKILL, "references")))
        citadas = set(re.findall(r"references/([\w.-]+\.md)", texto))
        self.assertEqual(citadas - existentes, set(), "SKILL.md cita referência que não existe")
        for nome in existentes:
            self.assertIn(nome, texto, "referência que o SKILL.md não cita")
        self.assertIn("scripts/ics.py", texto)

    def test_so_pastas_e_arquivos_permitidos(self):
        total = quantos = 0
        for atual, pastas, nomes in os.walk(SKILL):
            pastas[:] = [p for p in pastas if p != "__pycache__"]
            rel = os.path.relpath(atual, SKILL)
            if rel != ".":
                self.assertIn(rel.split(os.sep)[0], ("scripts", "references", "assets"), rel)
            for nome in nomes:
                caminho = os.path.join(atual, nome)
                self.assertFalse(os.path.islink(caminho), caminho)
                self.assertFalse(nome.startswith(".env"), caminho)
                self.assertNotRegex(nome.lower(), r"\.(zip|tar|gz|tgz|rar|7z|jar)$")
                total += os.path.getsize(caminho)
                quantos += 1
        self.assertLessEqual(quantos, 200)
        self.assertLessEqual(total, 10 * 1024 * 1024)

    def test_icone(self):
        icone = os.path.join(SKILL, "assets", "icon.png")
        with open(icone, "rb") as f:
            cabecalho = f.read(24)
        self.assertEqual(cabecalho[:8], b"\x89PNG\r\n\x1a\n")
        self.assertEqual(struct.unpack(">II", cabecalho[16:24]), (512, 512))
        self.assertLessEqual(os.path.getsize(icone), 512 * 1024)

    def test_fontes_tem_licenca(self):
        pasta = os.path.join(SKILL, "assets", "fontes")
        for nome in os.listdir(pasta):
            if nome.endswith(".woff2"):
                base = nome[:-6]
                licencas = [n for n in os.listdir(pasta) if n.startswith("LICENCA-") and base in n]
                self.assertTrue(licencas, "fonte sem licença: " + nome)


class TestCoerencia(unittest.TestCase):
    def test_secoes_de_stack_batem_com_stacks_md(self):
        titulos = set(re.findall(r"^## (.+)$", ler(SKILL, "references", "stacks.md"), re.M))
        no_script = set(re.findall(r'add\("([^"]+)"\)', inspect.getsource(ics.secoes_de_stack)))
        self.assertEqual(no_script, titulos)

    def test_categorias_batem_com_formato_md(self):
        texto = ler(SKILL, "references", "formato.md")
        seguranca = re.search(r"^\*\*Segurança:\*\* (.+)$", texto, re.M).group(1)
        engenharia = re.search(r"^\*\*Engenharia:\*\* (.+)$", texto, re.M).group(1)
        self.assertEqual(re.findall(r"`([^`]+)`", seguranca), ics.CATEGORIAS_SEGURANCA)
        self.assertEqual(re.findall(r"`([^`]+)`", engenharia), ics.CATEGORIAS_ENGENHARIA)

    def test_vocabulario_aparece_no_formato_md(self):
        texto = ler(SKILL, "references", "formato.md")
        for valor in ics.SEVERIDADES + ics.VEREDITOS + ics.LENTES:
            self.assertIn("`{}`".format(valor), texto)

    def test_versao_igual_em_todo_lugar(self):
        plugin = json.loads(ler(RAIZ_REPO, ".claude-plugin", "plugin.json"))
        self.assertEqual(plugin["name"], "ics")
        self.assertEqual(plugin["version"], ics.VERSAO)
        self.assertEqual(plugin["repository"], ics.REPO)
        self.assertEqual(plugin["license"], "MIT")
        mercado = json.loads(ler(RAIZ_REPO, ".claude-plugin", "marketplace.json"))
        self.assertEqual(mercado["name"], "oficina-ipd")
        self.assertEqual([(p["name"], p["source"]) for p in mercado["plugins"]], [("ics", "./")])
        topo = re.search(r"^## \[(\d+\.\d+\.\d+)\] - (\d{4}-\d{2}-\d{2})$", ler(RAIZ_REPO, "CHANGELOG.md"), re.M)
        self.assertIsNotNone(topo, "CHANGELOG sem versão no formato '## [x.y.z] - AAAA-MM-DD'")
        self.assertEqual(topo.group(1), ics.VERSAO)

    def test_comandos_do_plugin(self):
        pasta = os.path.join(RAIZ_REPO, "commands")
        nomes = sorted(os.listdir(pasta))
        self.assertEqual(nomes, ["completa.md", "diff.md", "rapida.md"])
        readme = ler(RAIZ_REPO, "README.md")
        for nome in nomes:
            campos, corpo = frontmatter(ler(pasta, nome))
            self.assertTrue(campos.get("description"), nome)
            self.assertIn("ipd-code-security", corpo, nome)
            # No plugin, o Claude Code chama o atalho pelo nome do plugin: commands/diff.md vira /ics:diff.
            self.assertIn("`/ics:{}`".format(nome[:-3]), readme)
        self.assertIn("/plugin install ics@oficina-ipd", readme)
        for nome in TEXTOS_COM_LINKS + ("CHANGELOG.md",):
            self.assertNotRegex(ler(RAIZ_REPO, nome), r"`/ics(-\w+)?`", nome + " cita um atalho que o plugin não cria")

    def test_readme_aponta_para_arquivos_que_existem(self):
        for nome in TEXTOS_COM_LINKS:
            texto = ler(RAIZ_REPO, nome)
            base = os.path.dirname(os.path.join(RAIZ_REPO, nome))
            alvos = re.findall(r"\]\((?!https?:|#|mailto:)([^)\s]+)\)", texto)
            alvos += re.findall(r'<img[^>]+src="(?!https?:)([^"]+)"', texto)
            for alvo in alvos:
                caminho = os.path.normpath(os.path.join(base, alvo.split("#")[0]))
                self.assertTrue(os.path.exists(caminho), "{} aponta para {}, que não existe".format(nome, alvo))

    def test_ancoras_existem(self):
        for nome in TEXTOS_COM_LINKS:
            texto = ler(RAIZ_REPO, nome)
            base = os.path.dirname(os.path.join(RAIZ_REPO, nome))
            for arquivo, ancora in re.findall(r"\]\((?!https?:|mailto:)([^)\s#]*)#([^)\s]+)\)", texto):
                destino = os.path.normpath(os.path.join(base, arquivo)) if arquivo else os.path.join(RAIZ_REPO, nome)
                self.assertIn(ancora, ancoras(destino), "{} aponta para {}#{}, que não existe".format(nome, arquivo, ancora))

    def test_readme_no_padrao_da_oficina(self):
        texto = ler(RAIZ_REPO, "README.md")
        titulos = re.findall(r"^#{1,4} .+$", texto, re.M)
        esperados = [
            "## Português", "### O que faz", "### Instalação (3 passos)", "#### Depois de instalar",
            "### Configurar a chave de IA", "### Riscos e limites", "### Privacidade e LGPD", "### FAQ",
            "### Changelog", "### Licença", "### Contribuindo",
            "## English", "### What it does", "### Install (3 steps)", "#### After install",
            "### Configure your AI key", "### Risks and limits", "### Privacy and LGPD", "### FAQ",
            "### Changelog", "### License", "### Contributing",
        ]
        posicao = 0
        for esperado in esperados:
            self.assertIn(esperado, titulos[posicao:], "faltou ou está fora de ordem: " + esperado)
            posicao = titulos.index(esperado, posicao) + 1
        for frase in ("Em uma frase:", "Pra quem:", "Não faz:", "**Não compartilhe a chave**",
                      "In one sentence:", "For:", "Does not:", "**Do not share the key**",
                      "**Preciso saber programar?**  \n", "**Os dados vão pra nuvem de vocês?**  \n",
                      "**Posso usar no meu time?**  \n", "**Deu erro. E agora?**  \n",
                      "**Do I need to know how to code?**  \n", "**Does my data go to your cloud?**  \n",
                      "**Can my team use it?**  \n", "**Something broke. Now what?**  \n",
                      "*Exceção declarada:*", "*Declared exception:*"):
            self.assertIn(frase, texto)

    def test_imagens_do_readme(self):
        for nome in ("banner.png", "relatorio-exemplo.png"):
            caminho = os.path.join(RAIZ_REPO, "docs", "img", nome)
            with open(caminho, "rb") as f:
                self.assertEqual(f.read(8), b"\x89PNG\r\n\x1a\n", nome)
            self.assertLessEqual(os.path.getsize(caminho), 1024 * 1024, nome)

    def test_gabarito_aponta_linhas_certas(self):
        texto = ler(RAIZ_REPO, "docs", "gabarito-loja-demo.md")
        citacoes = re.findall(r"`([\w./\[\]-]+):(\d+)`", texto)
        self.assertGreaterEqual(len(citacoes), 15)
        for arquivo, linha in citacoes:
            caminho = os.path.join(RAIZ_REPO, "exemplos", "loja-demo", arquivo)
            self.assertTrue(os.path.isfile(caminho), arquivo)
            with open(caminho, encoding="utf-8") as f:
                total = len(f.read().split("\n"))
            self.assertLessEqual(int(linha), total, "{}:{}".format(arquivo, linha))


@unittest.skipUnless(shutil.which("bash") and os.name != "nt", "instalar.sh é para macOS e Linux")
class TestInstalador(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="ics-instalador-")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def instalar(self, *args):
        env = dict(os.environ, HOME=self.tmp)
        return subprocess.run(["bash", os.path.join(RAIZ_REPO, "instalar.sh")] + list(args), env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=self.tmp)

    def test_sintaxe(self):
        r = subprocess.run(["bash", "-n", os.path.join(RAIZ_REPO, "instalar.sh")], stderr=subprocess.PIPE)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_instala_copia_limpa_e_guarda_a_anterior(self):
        destino = os.path.join(self.tmp, "skills")
        r = self.instalar("--destino", destino)
        self.assertEqual(r.returncode, 0, r.stdout.decode())
        instalada = os.path.join(destino, "ipd-code-security")
        self.assertTrue(os.path.isfile(os.path.join(instalada, "SKILL.md")))
        self.assertTrue(os.path.isfile(os.path.join(instalada, "scripts", "ics.py")))
        self.assertFalse(os.path.exists(os.path.join(instalada, "scripts", "__pycache__")))
        self.assertEqual(sorted(os.listdir(instalada)), ["SKILL.md", "assets", "references", "scripts"])
        with open(os.path.join(instalada, "nota-minha.txt"), "w") as f:
            f.write("x")
        r = self.instalar("--destino", destino)
        self.assertEqual(r.returncode, 0, r.stdout.decode())
        self.assertFalse(os.path.exists(os.path.join(instalada, "nota-minha.txt")))
        backups = os.path.join(self.tmp, ".ics-backup")
        guardadas = [os.path.join(a, n) for a, _p, ns in os.walk(backups) for n in ns if n == "nota-minha.txt"]
        self.assertEqual(len(guardadas), 1, r.stdout.decode())

    def test_detecta_agentes_instalados(self):
        os.makedirs(os.path.join(self.tmp, ".claude"))
        os.makedirs(os.path.join(self.tmp, ".agents"))
        r = self.instalar()
        self.assertEqual(r.returncode, 0, r.stdout.decode())
        for pasta in (".claude", ".agents"):
            self.assertTrue(os.path.isfile(os.path.join(self.tmp, pasta, "skills", "ipd-code-security", "SKILL.md")))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, ".hermes")))

    def test_instala_como_curl_bash_baixando_o_pacote(self):
        # Simula "curl ... | bash": o script chega pela entrada padrão e baixa o pacote (aqui, um arquivo local).
        raiz_pacote = os.path.join(self.tmp, "pacote", "ipd-code-security-main")
        shutil.copytree(SKILL, os.path.join(raiz_pacote, "skills", "ipd-code-security"),
                        ignore=shutil.ignore_patterns("__pycache__"))
        arquivo = os.path.join(self.tmp, "ics.tar.gz")
        with tarfile.open(arquivo, "w:gz") as tar:
            tar.add(raiz_pacote, arcname="ipd-code-security-main")
        env = dict(os.environ, HOME=self.tmp, ICS_ORIGEM="file://" + arquivo)
        with open(os.path.join(RAIZ_REPO, "instalar.sh"), "rb") as script:
            r = subprocess.run(["bash"], stdin=script, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               cwd=self.tmp)
        saida = r.stdout.decode()
        self.assertEqual(r.returncode, 0, saida)
        self.assertIn("Baixando", saida)
        for pasta in (".claude", ".agents"):
            self.assertTrue(os.path.isfile(os.path.join(self.tmp, pasta, "skills", "ipd-code-security", "SKILL.md")))

    def test_recusa_versao_estranha(self):
        r = self.instalar("--versao", "1.0; rm -rf ~")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("versão inválida", r.stdout.decode())


def empacotar_zip(destino):
    """Monta um .zip igual ao que o GitHub entrega: uma pasta no topo com o repositório dentro."""
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        for atual, pastas, nomes in os.walk(SKILL):
            pastas[:] = [p for p in pastas if p != "__pycache__"]
            for nome in nomes:
                completo = os.path.join(atual, nome)
                rel = os.path.relpath(completo, SKILL).replace(os.sep, "/")
                z.write(completo, "ipd-code-security-main/skills/ipd-code-security/" + rel)


SHELLS_POWERSHELL = [s for s in ("pwsh", "powershell") if shutil.which(s)]


@unittest.skipUnless(SHELLS_POWERSHELL, "PowerShell não está instalado")
class TestInstaladorWindows(unittest.TestCase):
    """Roda o instalar.ps1 no PowerShell 7 (pwsh) e, no Windows, também no Windows PowerShell 5.1."""

    @classmethod
    def setUpClass(cls):
        cls.site = tempfile.mkdtemp(prefix="ics-site-")
        shutil.copy(os.path.join(RAIZ_REPO, "instalar.ps1"), cls.site)
        empacotar_zip(os.path.join(cls.site, "pacote.zip"))
        with open(os.path.join(cls.site, "quebrado.zip"), "wb") as f:
            f.write(b"PK\x03\x04 isto era para ser um zip")
        pasta = cls.site

        class Servidor(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, directory=pasta, **kwargs)

            def guess_type(self, caminho):
                # O raw.githubusercontent.com entrega o .ps1 assim.
                return "text/plain; charset=utf-8" if caminho.endswith(".ps1") else "application/zip"

            def log_message(self, *args):
                pass

        cls.servidor = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Servidor)
        threading.Thread(target=cls.servidor.serve_forever, daemon=True).start()
        cls.url = "http://127.0.0.1:{}".format(cls.servidor.server_address[1])

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()
        cls.servidor.server_close()
        shutil.rmtree(cls.site, True)

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="ics-ps-")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def rodar(self, shell, casa, *args, **env_extra):
        os.makedirs(casa, exist_ok=True)
        unidade, resto = os.path.splitdrive(casa)
        env = {k: v for k, v in os.environ.items() if k != "ICS_ORIGEM"}
        env.update(HOME=casa, USERPROFILE=casa, HOMEDRIVE=unidade, HOMEPATH=resto, **env_extra)
        r = subprocess.run([shell, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass"] + list(args),
                           env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, cwd=self.tmp, timeout=300)
        return r.returncode, r.stdout.decode("utf-8", errors="replace")

    def arquivo(self, shell, casa, *args):
        return self.rodar(shell, casa, "-File", os.path.join(RAIZ_REPO, "instalar.ps1"), *args)

    def test_instala_copia_limpa_e_guarda_a_anterior(self):
        for shell in SHELLS_POWERSHELL:
            with self.subTest(shell=shell):
                casa = os.path.join(self.tmp, shell, "casa")
                destino = os.path.join(self.tmp, shell, "skills")
                rc, saida = self.arquivo(shell, casa, "-Destino", destino)
                self.assertEqual(rc, 0, saida)
                instalada = os.path.join(destino, "ipd-code-security")
                self.assertEqual(sorted(os.listdir(instalada)), ["SKILL.md", "assets", "references", "scripts"])
                self.assertFalse(os.path.exists(os.path.join(instalada, "scripts", "__pycache__")))
                with open(os.path.join(instalada, "nota-minha.txt"), "w") as f:
                    f.write("x")
                rc, saida = self.arquivo(shell, casa, "-Destino", destino)
                self.assertEqual(rc, 0, saida)
                self.assertFalse(os.path.exists(os.path.join(instalada, "nota-minha.txt")))
                guardadas = [n for _a, _p, ns in os.walk(os.path.join(casa, ".ics-backup")) for n in ns
                             if n == "nota-minha.txt"]
                self.assertEqual(len(guardadas), 1, saida)

    def test_detecta_agentes_instalados(self):
        for shell in SHELLS_POWERSHELL:
            with self.subTest(shell=shell):
                casa = os.path.join(self.tmp, shell, "casa")
                os.makedirs(os.path.join(casa, ".claude"))
                os.makedirs(os.path.join(casa, ".codex"))
                rc, saida = self.arquivo(shell, casa)
                self.assertEqual(rc, 0, saida)
                for pasta in (".claude", ".agents"):
                    self.assertTrue(os.path.isfile(os.path.join(casa, pasta, "skills", "ipd-code-security", "SKILL.md")),
                                    saida)
                self.assertFalse(os.path.exists(os.path.join(casa, ".hermes")))

    def test_irm_iex_baixa_o_pacote_e_nao_fecha_a_janela(self):
        comando = "irm {}/instalar.ps1 | iex; Write-Host sessao-viva".format(self.url)
        for shell in SHELLS_POWERSHELL:
            with self.subTest(shell=shell):
                casa = os.path.join(self.tmp, shell, "casa")
                rc, saida = self.rodar(shell, casa, "-Command", comando, ICS_ORIGEM=self.url + "/pacote.zip")
                self.assertEqual(rc, 0, saida)
                self.assertIn("Baixando a ICS", saida)
                self.assertIn("sessao-viva", saida)
                for pasta in (".claude", ".agents"):
                    self.assertTrue(os.path.isfile(os.path.join(casa, pasta, "skills", "ipd-code-security", "SKILL.md")),
                                    saida)
                # Se o download falha, avisa e a janela de quem colou o comando continua aberta.
                casa2 = os.path.join(self.tmp, shell, "casa2")
                rc, saida = self.rodar(shell, casa2, "-Command", comando, ICS_ORIGEM=self.url + "/nao-existe.zip")
                self.assertIn("sessao-viva", saida)
                self.assertIn("nao-existe.zip", saida)
                self.assertFalse(os.path.exists(os.path.join(casa2, ".claude")))
                # Pacote corrompido: diz o motivo e também não fecha a janela.
                casa3 = os.path.join(self.tmp, shell, "casa3")
                rc, saida = self.rodar(shell, casa3, "-Command", comando, ICS_ORIGEM=self.url + "/quebrado.zip")
                self.assertIn("sessao-viva", saida)
                self.assertIn("veio quebrado (", saida)
                self.assertFalse(os.path.exists(os.path.join(casa3, ".claude")))

    def test_recusa_versao_estranha(self):
        for shell in SHELLS_POWERSHELL:
            with self.subTest(shell=shell):
                rc, saida = self.arquivo(shell, os.path.join(self.tmp, shell, "casa"), "-Versao", "1.0; rm")
                self.assertNotEqual(rc, 0, saida)
                self.assertIn("use algo como v0.1.0", saida)


class TestHigiene(unittest.TestCase):
    def test_instaladores_sem_sudo(self):
        for nome in ("instalar.sh", "instalar.ps1"):
            self.assertNotRegex(ler(RAIZ_REPO, nome), r"(?m)^[^#]*\bsudo\b")

    def test_ps1_le_certo_no_windows_powershell(self):
        # O Windows PowerShell 5.1 lê arquivo sem BOM como Windows-1252. Os bytes 0x91 a 0x94 viram aspas
        # curvas, que o PowerShell trata como aspas de verdade e quebram as strings (vêm de Ó, Ô, Ñ, Ò, – e —).
        with open(os.path.join(RAIZ_REPO, "instalar.ps1"), "rb") as f:
            dados = f.read()
        self.assertNotRegex(dados, rb"[\x91-\x94]")
        self.assertFalse(dados.startswith(b"\xef\xbb\xbf"), "BOM atrapalha o 'irm | iex'")

    def test_sh_com_fim_de_linha_unix(self):
        with open(os.path.join(RAIZ_REPO, "instalar.sh"), "rb") as f:
            self.assertNotIn(b"\r\n", f.read())

    def test_nenhum_segredo_no_repositorio(self):
        achados = []
        for rel, texto in arquivos_de_texto():
            for descricao, mascarado in ics.achar_segredos(texto):
                if not ics.segredo_publico(descricao):
                    achados.append("{}: {} ({})".format(rel, descricao, mascarado))
        self.assertEqual(achados, [])

    def test_sem_caminho_pessoal_nem_email(self):
        email = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b")
        permitidos = (".invalid", "users.noreply.github.com", "example.com", "exemplo.com")
        for rel, texto in arquivos_de_texto():
            if rel.startswith(os.path.join("skills", "ipd-code-security", "assets", "fontes")):
                continue
            self.assertNotRegex(texto, r"/Users/[A-Za-z]|C:\\Users\\[A-Za-z]", rel)
            for achado in email.findall(texto):
                self.assertTrue(achado.endswith(permitidos), "{}: e-mail {}".format(rel, achado))

    def test_sem_emoji_nem_travessao_nos_textos(self):
        emoji = re.compile("[\U0001F000-\U0001FAFF\uFE0F]")
        for rel, texto in arquivos_de_texto():
            if rel.endswith(".md"):
                self.assertIsNone(emoji.search(texto), rel)
                self.assertNotIn("\u2014", texto, "travessão em " + rel)


if __name__ == "__main__":
    unittest.main()
