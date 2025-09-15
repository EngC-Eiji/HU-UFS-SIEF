from selenium import webdriver
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.common.by import By
from selenium.common.exceptions import StaleElementReferenceException
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
import time
import os
import sys
import subprocess

from pathlib import Path
import ctypes
from datetime import datetime, timedelta
from selenium.common.exceptions import TimeoutException

hoje = datetime.today()   #Data final do filtro do relatorio, nesse caso esta para a data de hoje.
data_inicio = hoje - timedelta(days=40)          #Data inicial do filtro do relatorio, nesse caso esta para 7 dias atras

data_inicio_formatada = data_inicio.strftime('%d/%m/%Y') #Data inicial formatada
hoje_formatada = hoje.strftime('%d/%m/%Y')         #Data final formatada

# Determina o caminho do executável (se for .exe) ou do script (se for .py)
if getattr(sys, 'frozen', False):
    # Se estiver rodando como um .exe (congelado pelo PyInstaller)
    application_path = os.path.dirname(sys.executable)
else:
    # Se estiver rodando como um script .py normal
    application_path = os.path.dirname(__file__)

# O caminho completo para o chromedriver.exe
chromedriver_path = os.path.join(application_path, 'chromedriver.exe')


# --- CONFIGURAÇÃO DO MODO HEADLESS ---
chrome_options = Options()
#chrome_options.add_argument("--headless=new")  # Executa o Chrome em modo headless (sem interface gráfica)
#chrome_options.add_argument("--window-size=1920,1080") # Ajuda a evitar que sites se comportem de forma estranha
#chrome_options.add_argument("--disable-gpu") # Necessário em alguns sistemas

#Use o modo headless "novo" (mais estável nas versões recentes do Chrome)
chrome_options.add_argument("--headless=new")
# Força viewport grande para evitar layout mobile
chrome_options.add_argument("--window-size=1920,1080")

# Itens que ajudam em ambientes CI/Linux
chrome_options.add_argument("--disable-gpu")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("--no-sandbox")
# (Opcional, mas ajuda quando o site muda markup por user-agent)
chrome_options.add_argument(
    "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/127.0.0.0 Safari/537.36"
)


# --- Inicia o Selenium
service = Service(executable_path=chromedriver_path)
driver = webdriver.Chrome(service=service,options=chrome_options) # ,options=chrome_options

driver.execute_cdp_cmd("Emulation.setDeviceMetricsOverride", {
    "width": 1920, "height": 1080, "deviceScaleFactor": 1, "mobile": False
})

driver.maximize_window()
driver.get("https://hu-ufs.arkmeds.com/usuarios/conectar?next=/")
assert "Arkmeds" in driver.title

driver.find_element(By.CLASS_NAME, "btn-entrar").click()

ebserh_btn = WebDriverWait(driver, 15).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "input[value='ebserhlogin']"))
    )
driver.execute_script("arguments[0].scrollIntoView();", ebserh_btn)
driver.execute_script("arguments[0].click();", ebserh_btn)

# Aguarda o campo de e-mail e digita o e-mail
email_input = WebDriverWait(driver, 15).until(
    EC.presence_of_element_located((By.ID, "i0116"))
)
email_input.send_keys("caio.idogawa@ebserh.gov.br")

# Aguarda o botão "Próximo" e clica
next_btn = WebDriverWait(driver, 15).until(
    EC.element_to_be_clickable((By.ID, "idSIButton9"))
).click()

# Aguarda o campo de senha e digita a senha
password_input = WebDriverWait(driver, 15).until(
    EC.presence_of_element_located((By.ID, "i0118"))
).send_keys("Ce632611")

# Aguarda o botão "Entrar" e clica
try:
    # 1. Aguarda o botão "Entrar" e o localiza
    next_btn = WebDriverWait(driver, 15).until(
        EC.element_to_be_clickable((By.ID, "idSIButton9"))
    )
    # 2. Tenta clicar no botão
    next_btn.click()
    print("Botão 'Entrar' clicado com sucesso.")
except StaleElementReferenceException:
    print("Exceção StaleElementReferenceException capturada no clique inicial. Relocalizando e tentando novamente.")
    # Se o elemento se tornou obsoleto, localiza-o novamente e tenta clicar
    next_btn = WebDriverWait(driver, 15).until(
        EC.element_to_be_clickable((By.ID, "idSIButton9"))
    )
    next_btn.click()
    print("Botão 'Entrar' relocalizado e clicado com sucesso.")
except Exception as e:
    # Captura outras exceções inesperadas
    print(f"Ocorreu um erro inesperado ao tentar clicar no botão: {e}")

# Aguarda o menu "servicos" e clica
menu_servicos = WebDriverWait(driver, 15).until(
    EC.presence_of_element_located((By.XPATH, '//*[@id="servicos"]/a'))
).click()
time.sleep(1)

# Aguarda o link de ordem de serviço e clica
ordem_servico_link = WebDriverWait(driver, 15).until(
    EC.presence_of_element_located((By.CSS_SELECTOR, "a[href='/ordem_servico/']"))
).click()

# Aguarda o ícone de análise de dados e clica
data_analyze_icon = WebDriverWait(driver, 15).until(
    EC.presence_of_element_located((By.ID, 'data_analyze_icon'))
).click()
driver.switch_to.window(driver.window_handles[-1])

# Preencher o campo de intervalo de tempo do relatório
intervalo_input = WebDriverWait(driver, 15).until(
    EC.presence_of_element_located((By.ID, "id_intervalo"))
)
intervalo_input.clear()  # Limpa o campo, se necessário
intervalo_input.send_keys(f"{data_inicio_formatada} - {hoje_formatada}")  # Altere o intervalo do relatorio

container = WebDriverWait(driver, 20).until(
    EC.presence_of_element_located((By.ID, "div_id_colunas_opcionais"))
)

# --- INÍCIO DO CÓDIGO PARA O PRIMEIRO DROPDOWN (COLUNAS) ---
try:
    print("Processando primeiro dropdown: Colunas...")
    # 1.A: Localiza e ABRE o primeiro dropdown com clique JavaScript
    # Usamos um seletor XPath mais específico para garantir que pegamos o botão certo
    colunas_dropdown_button = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.XPATH, "//select[@id='id_colunas_opcionais']/following-sibling::div/button"))
    )
    driver.execute_script("arguments[0].click();", colunas_dropdown_button)

    # 1.B: Localiza e CLICA em "Todos" no primeiro dropdown com clique JavaScript
    select_all_colunas_input = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.XPATH, "//select[@id='id_colunas_opcionais']/following-sibling::div//li[contains(@class, 'multiselect-all')]//input"))
    )
    driver.execute_script("arguments[0].click();", select_all_colunas_input)
    print("Primeiro dropdown ('Colunas') selecionado com sucesso.")

except TimeoutException:
    print("ERRO: Falha ao interagir com o primeiro dropdown ('Colunas').")


# --- INÍCIO DO CÓDIGO PARA O SEGUNDO DROPDOWN (KPIs) ---
try:
    print("\nProcessando segundo dropdown: KPIs...")
    # 2.A: Localiza e ABRE o segundo dropdown com clique JavaScript
    kpi_dropdown_button = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "#div_id_kpis button.multiselect.dropdown-toggle"))
    )
    driver.execute_script("arguments[0].click();", kpi_dropdown_button)

    # 2.B: Localiza e CLICA em "Todos" no segundo dropdown com clique JavaScript
    select_all_kpi_input = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "#div_id_kpis li.multiselect-all input[type='checkbox']"))
    )
    driver.execute_script("arguments[0].click();", select_all_kpi_input)
    print("Segundo dropdown ('KPIs') selecionado com sucesso.")

except TimeoutException:
    print("ERRO: Falha ao interagir com o segundo dropdown ('KPIs').")

# --- INÍCIO DO CÓDIGO PARA O TERCEIRO DROPDOWN (KPIs Por OS) ---
try:
    print("\nProcessando terceiro dropdown: KPIs Por OS...")
    # 3.A: Localiza e ABRE o terceiro dropdown com clique JavaScript
    kpis2_dropdown_button = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "#div_id_kpis2 button.multiselect.dropdown-toggle"))
    )
    driver.execute_script("arguments[0].click();", kpis2_dropdown_button)

    # 3.B: Localiza e CLICA em "Todos" no terceiro dropdown com clique JavaScript
    select_all_kpis2_input = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, "#div_id_kpis2 li.multiselect-all input[type='checkbox']"))
    )
    driver.execute_script("arguments[0].click();", select_all_kpis2_input)
    print("Terceiro dropdown ('KPIs Por OS') selecionado com sucesso.")

except TimeoutException:
    print("ERRO: Falha ao interagir com o terceiro dropdown ('KPIs Por OS').")

# --- Clicar no botão de exportar ---
try:
    # Localiza o botão "Exportar" (não precisa estar visível)
    export_button = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.XPATH, "//button[strong[text()='Exportar']]"))
    )
    
    # Clica no botão usando JavaScript, que funciona mesmo fora da tela
    driver.execute_script("arguments[0].click();", export_button)
    print("\nBotão 'Exportar' clicado com sucesso.")

except TimeoutException:
    print("ERRO: Botão 'Exportar' não foi encontrado na página.")

################## ESPERAR PELO DOWNLOAD ##################

# ============================================================
# Configurações
# ============================================================
caminho_downloads = os.path.join(os.path.expanduser('~'), 'Downloads')
tempo_maximo_espera = 60  # segundos

# Caminho fixo do Excel que SEMPRE será aberto ao confirmar
caminho_excel_fixado = "C:\\Users\\caio.idogawa\\OneDrive - EBSERH\\Dashboard PowerBI\\Acompanhamento_Arkmeds\\AA_Entrada_Dados_OS.xlsm"

# ============================================================
# 1) Lista os arquivos .xls que já existem
# ============================================================
arquivos_xls_antes = {f for f in os.listdir(caminho_downloads) if f.endswith('.xls')}

print("Aguardando a chegada do novo arquivo .xls...")
tempo_inicial = time.time()
download_concluido = False
nome_do_arquivo = None  # será preenchido ao detectar um novo .xls

# ============================================================
# 2) Inicia o loop de espera pelo novo .xls
#    (em caso de múltiplos novos, escolhe o mais recente)
# ============================================================
while time.time() - tempo_inicial < tempo_maximo_espera:
    arquivos_xls_depois = {f for f in os.listdir(caminho_downloads) if f.endswith('.xls')}
    novos_arquivos = arquivos_xls_depois - arquivos_xls_antes

    if novos_arquivos:
        # Escolhe o mais recente por data de modificação
        def _mtime(fn):
            return os.path.getmtime(os.path.join(caminho_downloads, fn))
        nome_do_arquivo = max(novos_arquivos, key=_mtime)

        print(f"Download concluído com sucesso! Novo arquivo: {nome_do_arquivo}")
        time.sleep(2)  # Pausa de segurança para garantir que o download terminou
        download_concluido = True
        break

    time.sleep(1)  # Espera 1 segundo antes de checar de novo

# ============================================================
# 3) Ação pós-download: janela perguntando se deseja abrir o Excel fixo
# ============================================================
def abrir_arquivo_no_sistema(caminho_alvo: str):
    """Abre o arquivo no aplicativo padrão do sistema (Excel para .xls/.xlsx, em geral)."""
    if not os.path.exists(caminho_alvo):
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho_alvo}")

    if sys.platform.startswith('win'):
        os.startfile(caminho_alvo)  # type: ignore[attr-defined]
    elif sys.platform == 'darwin':  # macOS
        subprocess.call(['open', caminho_alvo])
    else:  # Linux e similares
        subprocess.call(['xdg-open', caminho_alvo])

if download_concluido and nome_do_arquivo:
    try:
        # GUI com Tkinter
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()  # oculta a janela principal

        mensagem = (
            "DOWNLOAD CONCLUÍDO COM SUCESSO!\n\n"
            f"Novo arquivo detectado: {nome_do_arquivo}\n\n"
            "Deseja abrir agora o arquivo do Excel fixo?\n\n"
            f"{caminho_excel_fixado}\n\nPlanilha de atualização de dados."
        )
        deseja_abrir = messagebox.askyesno("Download concluído", mensagem)

        if deseja_abrir:
            try:
                abrir_arquivo_no_sistema(caminho_excel_fixado)
            except Exception as e:
                messagebox.showerror("Erro ao abrir arquivo", f"Não foi possível abrir o arquivo.\n\nDetalhes: {e}")

        root.destroy()

    except Exception as e:
        # Fallback para ambientes sem GUI (ex.: servidor/VM)
        print("Aviso: não foi possível exibir a janela de confirmação (GUI).")
        print(f"Motivo: {e}")
        resp = input(
            f"DOWNLOAD CONCLUÍDO: {nome_do_arquivo}. "
            f"Deseja abrir o Excel fixo? (s/n): "
        ).strip().lower()
        if resp == 's':
            try:
                abrir_arquivo_no_sistema(caminho_excel_fixado)
            except Exception as err:
                print(f"ERRO: Não foi possível abrir o arquivo. Detalhes: {err}")

# ============================================================
# 4) Tratamento de erro se nenhum .xls novo foi encontrado
# ============================================================
if not download_concluido:
    print("ERRO: Nenhum novo arquivo .xls foi encontrado após o tempo de espera.")

# ============================================================
# 5) Fechar o navegador com segurança
# ============================================================
print("Fechando o navegador.")
try:
    driver.quit()
except NameError:
    # Caso 'driver' não exista neste escopo (por exemplo, se este arquivo for executado isoladamente)
    pass













'''
caminho_downloads = os.path.join(os.path.expanduser('~'), 'Downloads')
tempo_maximo_espera = 60

# 1. Lista os arquivos .xls que já existem
arquivos_xls_antes = {f for f in os.listdir(caminho_downloads) if f.endswith('.xls')}

print("Aguardando a chegada do novo arquivo .xls...")
tempo_inicial = time.time()
download_concluido = False

# 2. Inicia o loop de espera
while time.time() - tempo_inicial < tempo_maximo_espera:
    # Verifica os arquivos .xls novamente
    arquivos_xls_depois = {f for f in os.listdir(caminho_downloads) if f.endswith('.xls')}

    # compara as listas para ver se há algum novo arquivo
    novos_arquivos = arquivos_xls_depois - arquivos_xls_antes
    
    # 3. Se um novo arquivo apareceu, o download terminou!
    if novos_arquivos:
        nome_do_arquivo = novos_arquivos.pop()
        print(f"Download concluído com sucesso! Novo arquivo: {nome_do_arquivo}")
        time.sleep(2) # Pausa de segurança
        download_concluido = True
        break # Encerra a espera

    time.sleep(1) # Espera 1 segundo antes de checar de novo

if not download_concluido:
    print("ERRO: Nenhum novo arquivo .xls foi encontrado após o tempo de espera.")

# fechar o navegador com segurança
print("Fechando o navegador.")
driver.quit()









import tkinter as tk
from tkinter import messagebox

# Exibir janela de sucesso com tkinter
root = tk.Tk()
root.withdraw()  # Oculta a janela principal

# Exibe uma janela de mensagem
tk.messagebox.showinfo("Download Concluído", "A planilha foi baixada com sucesso!")

root.destroy()
'''