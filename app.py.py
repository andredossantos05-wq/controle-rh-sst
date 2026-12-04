import os
import sqlite3
import smtplib
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import Flask, request, jsonify, render_template_string, redirect, url_for, send_from_directory

# ==========================================
# CONFIGURAÇÕES DE PRODUÇÃO (AJUSTE AQUI)
# ==========================================
SMTP_SERVER = "://gmail.com"        # Servidor SMTP (Ex: ://gmail.com)
SMTP_PORT = 587                       # Porta padrão para TLS
EMAIL_REMETENTE = "seu_email@gmail.com" # Seu e-mail que enviará os alertas
EMAIL_SENHA = "sua_senha_de_app"      # Senha de App gerada no painel da sua conta de e-mail

app = Flask(__name__)
UPLOAD_FOLDER = 'certificados_pdf'
DB_NAME = 'controle_rh_sst.db'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS colaboradores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            email TEXT,
            whatsapp TEXT,
            data_admissao TEXT,
            venc_experiencia TEXT,
            venc_aso TEXT,
            venc_folga TEXT,
            venc_ferias TEXT
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS treinamentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            colaborador_id INTEGER,
            nr_tipo TEXT,
            data_vencimento TEXT,
            certificado_path TEXT,
            FOREIGN KEY(colaborador_id) REFERENCES colaboradores(id)
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# MOTOR REAL DE ENVIO DE E-MAILS (SMTP)
def enviar_email_alerta(destinatario, nome_colaborador, nr_tipo, data_venc):
    if EMAIL_REMETENTE == "seu_email@gmail.com":
        print("⚠️ Configuração de e-mail padrão detectada. Pulando envio real.")
        return False
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL_REMETENTE
        msg['To'] = destinatario
        msg['Subject'] = f"⚠️ ALERTA DE VENCIMENTO: Reciclagem de {nr_tipo}"

        corpo = f"""
        <html>
        <body style="font-family: Arial, sans-serif; color: #333;">
            <h2 style="color: #d97706;">Aviso de Segurança do Trabalho</h2>
            <p>Olá, Prezado(a),</p>
            <p>Identificamos em nosso sistema que o treinamento da <strong>{nr_tipo}</strong> do colaborador <strong>{nome_colaborador}</strong> está próximo do vencimento legal.</p>
            <p>📅 <strong>Data de Vencimento:</strong> {data_venc}</p>
            <p style="background-color: #fef3c7; padding: 10px; border-left: 4px solid #d97706;">
                Por favor, providencie o agendamento da reciclagem regulamentar o quanto antes para manter a empresa em conformidade.
            </p>
            <br>
            <small>Sistema de Controle Automatizado SST & RH Command Center</small>
        </body>
        </html>
        """
        msg.attach(MIMEText(corpo, 'html'))
        
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(EMAIL_REMETENTE, EMAIL_SENHA)
        server.sendmail(EMAIL_REMETENTE, destinatario, msg.as_string())
        server.quit()
        return True
    except Exception as e:
        print(f"❌ Erro crítico ao enviar e-mail via SMTP: {e}")
        return False

# ROTINA DE VARREDURA AUTOMÁTICA
def verificar_e_disparar_alertas():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    hoje = datetime.now()
    limite_alerta = hoje + timedelta(days=30)
    
    cursor.execute('''
        SELECT c.nome, c.email, t.nr_tipo, t.data_vencimento 
        FROM treinamentos t
        JOIN colaboradores c ON t.colaborador_id = c.id
    ''')
    
    alertas_disparados = []
    for nome, email, nr_tipo, data_venc_str in cursor.fetchall():
        try:
            venc = datetime.strptime(data_venc_str, '%Y-%m-%d')
            if hoje <= venc <= limite_alerta:
                sucesso = enviar_email_alerta(email, nome, nr_tipo, datetime.strftime(venc, '%d/%m/%Y'))
                alertas_disparados.append({
                    "colaborador": nome, 
                    "nr": nr_tipo, 
                    "vencimento": data_venc_str,
                    "email_enviado": sucesso
                })
        except ValueError:
            continue
    conn.close()
    return alertas_disparados

# INTERFACE DASHBOARD (HTML5 / TAILWIND CSS)
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <title>SST & RH Command Center</title>
    <script src="https://tailwindcss.com"></script>
</head>
<body class="bg-gray-900 text-gray-100 min-h-screen p-8">
    <div class="max-w-7xl mx-auto">
        <header class="flex justify-between items-center mb-8 border-b border-gray-800 pb-4">
            <div>
                <h1 class="text-3xl font-extrabold text-blue-500 tracking-tight">SST & RH Command Center</h1>
                <p class="text-sm text-gray-400 mt-1">Controle Comercial Unificado de Prazos, Férias e NRs</p>
            </div>
            <button onclick="verificarAlertas()" class="bg-amber-600 hover:bg-amber-500 px-5 py-2.5 rounded-lg font-semibold text-sm transition shadow-lg flex items-center gap-2">
                🔔 Disparar Alertas de E-mail (30 dias)
            </button>
        </header>

        <!-- Formulário -->
        <div class="bg-gray-800 p-6 rounded-xl border border-gray-700 shadow-2xl mb-8">
            <h2 class="text-xl font-bold mb-4 text-gray-200 flex items-center gap-2">➕ Cadastrar Funcionário e Registro Inicial</h2>
            <form action="/api/cadastro" method="POST" enctype="multipart/form-data" class="grid grid-cols-1 md:grid-cols-4 gap-4">
                <input type="text" name="nome" placeholder="Nome Completo" required class="bg-gray-700 border border-gray-600 p-2.5 rounded text-white focus:ring-2 focus:ring-blue-500 focus:outline-none">
                <input type="email" name="email" placeholder="E-mail Institucional / Pessoal" required class="bg-gray-700 border border-gray-600 p-2.5 rounded text-white focus:ring-2 focus:ring-blue-500 focus:outline-none">
                <input type="text" name="whatsapp" placeholder="WhatsApp (Ex: 11999999999)" required class="bg-gray-700 border border-gray-600 p-2.5 rounded text-white focus:ring-2 focus:ring-blue-500 focus:outline-none">
                <input type="date" name="data_admissao" placeholder="Data de Admissão" required class="bg-gray-700 border border-gray-600 p-2.5 rounded text-white focus:ring-2 focus:ring-blue-500 focus:outline-none">
                
                <div class="border-t border-gray-700 col-span-1 md:col-span-4 my-2"></div>
                
                <select name="nr_tipo" class="bg-gray-700 border border-gray-600 p-2.5 rounded text-white focus:ring-2 focus:ring-blue-500 focus:outline-none">
                    <option value="NR 06">NR 06 - EPI</option>
                    <option value="NR 12">NR 12 - Máquinas e Equipamentos</option>
                    <option value="NR 18">NR 18 - Construção Civil</option>
                    <option value="NR 18 Sinaleiro">NR 18 - Sinaleiro</option>
                    <option value="NR 18 PEMT">NR 18 - PEMT</option>
                    <option value="NR 20">NR 20 - Inflamáveis</option>
                    <option value="NR 34">NR 34 - Trabalho a Quente</option>
                    <option value="NR 35">NR 35 - Trabalho em Altura</option>
                </select>
                <input type="date" name="venc_nr" required class="bg-gray-700 border border-gray-600 p-2.5 rounded text-white focus:ring-2 focus:ring-blue-500 focus:outline-none">
                <div class="flex items-center md:col-span-2 bg-gray-700/50 p-1.5 border border-gray-600 border-dashed rounded">
                    <label class="text-xs text-gray-400 mx-2">Upload Certificado (PDF):</label>
                    <input type="file" name="certificado" accept=".pdf" required class="text-sm text-gray-400 file:bg-blue-600 file:text-white file:border-0 file:py-1.5 file:px-3 file:rounded file:hover:bg-blue-500 cursor-pointer">
                </div>
                
                <button type="submit" class="md:col-span-4 bg-blue-600 hover:bg-blue-500 text-white font-bold py-3 rounded-lg transition shadow-lg">
                    Salvar Dados no Banco de Dados
                </button>
            </form>
        </div>

        <!-- Tabela -->
        <div class="bg-gray-800 rounded-xl border border-gray-700 shadow-2xl overflow-hidden">
            <div class="p-6 border-b border-gray-700">
                <h2 class="text-xl font-bold text-gray-200">📋 Matriz Geral de Controle e Conformidade</h2>
            </div>
            <div class="overflow-x-auto">
                <table class="w-full text-left border-collapse">
                    <thead>
                        <tr class="bg-gray-700/50 text-gray-300 text-xs uppercase font-semibold tracking-wider">
                            <th class="p-4 border-b border-gray-700">Colaborador / Contato</th>
                            <th class="p-4 border-b border-gray-700">Admissão</th>
                            <th class="p-4 border-b border-gray-700">Exp. (90d)</th>
                            <th class="p-4 border-b border-gray-700">Exame ASO</th>
                            <th class="p-4 border-b border-gray-700">Férias (Limite)</th>
                            <th class="p-4 border-b border-gray-700">Treinamento Ativo</th>
                            <th class="p-4 border-b border-gray-700">Venc. Treinamento</th>
                            <th class="p-4 border-b border-gray-700 text-center">Ações / Arquivos</th>
                        </tr>
                    </thead>
