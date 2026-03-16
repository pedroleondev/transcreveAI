import os
from flask import Flask, request, jsonify, send_from_directory, render_template_string
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
UPLOAD_FOLDER = 'D:/all/TEXTOS_QUE_VENDEM_2025/VÍDEOS/whisper-docker/audio-files'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

API_KEY = os.getenv('OPENAI_API_KEY', '')

HTML = '''
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>TranscreveAI</title>
    <style>
        * { box-sizing: border-box; }
        body { font-family: Arial; margin: 0; background: #f0f0f0; }
        .container { display: flex; min-height: 100vh; }
        .sidebar { width: 300px; background: #2c3e50; color: white; padding: 20px; }
        .sidebar h2 { margin-top: 0; }
        .sidebar a { color: white; text-decoration: none; display: block; padding: 10px; border-radius: 5px; margin-bottom: 5px; }
        .sidebar a:hover { background: #34495e; }
        .sidebar a.active { background: #3498db; }
        .main { flex: 1; padding: 30px; }
        .box { background: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; }
        h1 { color: #2c3e50; }
        input[type="file"] { margin: 10px 0; }
        button { padding: 12px 24px; background: #27ae60; color: white; border: none; border-radius: 5px; cursor: pointer; font-size: 16px; }
        button:disabled { background: #ccc; }
        button:hover:not(:disabled) { background: #219a52; }
        #msg { margin: 15px 0; padding: 10px; text-align: center; border-radius: 5px; }
        .success { background: #d4edda; color: #155724; }
        .error { background: #f8d7da; color: #721c24; }
        textarea { width: 100%; height: 500px; padding: 15px; font-size: 14px; border: 1px solid #ddd; border-radius: 5px; font-family: monospace; }
        .btn-salvar { background: #3498db; margin-left: 10px; }
        .btn-salvar:hover { background: #2980b9; }
        .file-list { list-style: none; padding: 0; }
        .file-list li { padding: 10px; margin: 5px 0; background: #34495e; border-radius: 5px; cursor: pointer; }
        .file-list li:hover { background: #3d566e; }
        .file-list li.ativa { background: #3498db; }
    </style>
</head>
<body>
    <div class="container">
        <div class="sidebar">
            <h2>Arquivos</h2>
            <ul class="file-list" id="fileList"></ul>
        </div>
        <div class="main">
            <h1>TranscreveAI</h1>
            <div class="box" id="uploadBox">
                <h3>1. Enviar arquivo</h3>
                <input type="file" id="arquivo" accept="audio/*,video/*">
                <button onclick="enviar()">Enviar</button>
                <button id="btnTranscrever" onclick="transcrever()" disabled>Transcrever</button>
                <div id="msg"></div>
            </div>
            <div class="box" id="editorBox" style="display:none;">
                <h3>Editar Transcrição</h3>
                <button class="btn-salvar" onclick="salvar()">Salvar</button>
                <button class="btn-salvar" onclick="deletar()" style="background:#e74c3c;">Excluir</button>
                <textarea id="editor"></textarea>
            </div>
        </div>
    </div>
    <script>
        let arquivoEnviado = null;
        let arquivoAtual = null;

        async function carregarLista() {
            const resp = await fetch('/arquivos');
            const data = await resp.json();
            document.getElementById('fileList').innerHTML = data.arquivos.map(a => 
                `<li onclick="abrir('${a}')" class="${arquivoAtual === a ? 'ativa' : ''}">${a}</li>`
            ).join('') || '<li>Nenhum arquivo</li>';
        }

        async function enviar() {
            const input = document.getElementById('arquivo');
            if (!input.files[0]) return mostra('Selecione um arquivo', 'error');
            
            mostra('Enviando...', '');
            const form = new FormData();
            form.append('file', input.files[0]);
            
            const resp = await fetch('/upload', { method: 'POST', body: form });
            const data = await resp.json();
            
            if (data.ok) {
                arquivoEnviado = data.nome;
                mostra('Arquivo enviado!', 'success');
                document.getElementById('btnTranscrever').disabled = false;
            } else {
                mostra('Erro: ' + data.erro, 'error');
            }
        }

        async function transcrever() {
            if (!arquivoEnviado) return;
            
            mostra('Transcrevendo...', '');
            document.getElementById('btnTranscrever').disabled = true;
            
            const resp = await fetch('/transcrever', { 
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({nome: arquivoEnviado})
            });
            const data = await resp.json();
            
            if (data.ok) {
                mostra('Concluído!', 'success');
                arquivoEnviado = null;
                document.getElementById('btnTranscrever').disabled = true;
                document.getElementById('arquivo').value = '';
                carregarLista();
            } else {
                mostra('Erro: ' + data.erro, 'error');
                document.getElementById('btnTranscrever').disabled = false;
            }
        }

        function mostra(texto, tipo) {
            const el = document.getElementById('msg');
            el.textContent = texto;
            el.className = tipo;
        }

        async function abrir(nome) {
            arquivoAtual = nome;
            carregarLista();
            
            const resp = await fetch('/ler/' + nome);
            const data = await resp.json();
            
            document.getElementById('uploadBox').style.display = 'none';
            document.getElementById('editorBox').style.display = 'block';
            document.getElementById('editor').value = data.texto;
        }

        async function salvar() {
            if (!arquivoAtual) return;
            
            const texto = document.getElementById('editor').value;
            const resp = await fetch('/salvar', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({nome: arquivoAtual, texto: texto})
            });
            const data = await resp.json();
            mostra(data.ok ? 'Salvo!' : 'Erro', data.ok ? 'success' : 'error');
        }

        async function deletar() {
            if (!arquivoAtual) return;
            if (!confirm('Excluir arquivo?')) return;
            
            const resp = await fetch('/deletar', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({nome: arquivoAtual})
            });
            const data = await resp.json();
            if (data.ok) {
                arquivoAtual = null;
                document.getElementById('editorBox').style.display = 'none';
                document.getElementById('uploadBox').style.display = 'block';
                carregarLista();
            }
        }

        carregarLista();
    </script>
</body>
</html>
'''

@app.route('/')
def index():
    return HTML

@app.route('/upload', methods=['POST'])
def upload():
    if 'file' not in request.files:
        return jsonify({'ok': False, 'erro': 'Nenhum arquivo'})
    
    file = request.files['file']
    if not file.filename:
        return jsonify({'ok': False, 'erro': 'Sem nome'})
    
    nome = file.filename
    caminho = os.path.join(UPLOAD_FOLDER, nome)
    file.save(caminho)
    
    return jsonify({'ok': True, 'nome': nome})

@app.route('/transcrever', methods=['POST'])
def transcrever():
    import requests
    
    data = request.json
    nome = data.get('nome')
    if not nome:
        return jsonify({'ok': False, 'erro': 'Sem nome'})
    
    caminho = os.path.join(UPLOAD_FOLDER, nome)
    if not os.path.exists(caminho):
        return jsonify({'ok': False, 'erro': 'Arquivo não existe'})
    
    try:
        with open(caminho, 'rb') as f:
            files = {'file': (nome, f, 'audio/wav')}
            data = {'model': 'gpt-4o-mini-transcribe', 'language': 'pt'}
            headers = {'Authorization': f'Bearer {API_KEY}'}
            
            resp = requests.post('https://api.openai.com/v1/audio/transcriptions', 
                               headers=headers, files=files, data=data, timeout=600)
            
            if resp.status_code == 200:
                texto = resp.json().get('text', '')
                base = os.path.splitext(nome)[0]
                with open(os.path.join(UPLOAD_FOLDER, f'{base}.txt'), 'w', encoding='utf-8') as out:
                    out.write(texto)
                return jsonify({'ok': True})
            else:
                return jsonify({'ok': False, 'erro': f'API: {resp.status_code}'})
    except Exception as e:
        return jsonify({'ok': False, 'erro': str(e)})

@app.route('/arquivos')
def arquivos():
    lista = [f for f in os.listdir(UPLOAD_FOLDER) if f.endswith('.txt')]
    return jsonify({'arquivos': sorted(lista)})

@app.route('/ler/<nome>')
def ler(nome):
    caminho = os.path.join(UPLOAD_FOLDER, nome)
    if os.path.exists(caminho):
        with open(caminho, 'r', encoding='utf-8') as f:
            return jsonify({'texto': f.read()})
    return jsonify({'texto': ''})

@app.route('/salvar', methods=['POST'])
def salvar():
    data = request.json
    nome = data.get('nome')
    texto = data.get('texto', '')
    
    caminho = os.path.join(UPLOAD_FOLDER, nome)
    try:
        with open(caminho, 'w', encoding='utf-8') as f:
            f.write(texto)
        return jsonify({'ok': True})
    except Exception as e:
        return jsonify({'ok': False, 'erro': str(e)})

@app.route('/deletar', methods=['POST'])
def deletar():
    data = request.json
    nome = data.get('nome')
    
    caminho = os.path.join(UPLOAD_FOLDER, nome)
    try:
        if os.path.exists(caminho):
            os.remove(caminho)
        return jsonify({'ok': True})
    except Exception as e:
        return jsonify({'ok': False, 'erro': str(e)})

@app.route('/visualizar/<nome>')
def visualizar(nome):
    return send_from_directory(UPLOAD_FOLDER, nome, mimetype='text/plain')

if __name__ == '__main__':
    print('Servidor: http://localhost:5000')
    app.run(port=5000)