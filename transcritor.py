import os
from flask import Flask, request, jsonify, send_from_directory
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
UPLOAD_FOLDER = 'D:/all/TEXTOS_QUE_VENDEM_2025/VÍDEOS/whisper-docker/audio-files'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

API_KEY = os.getenv('OPENAI_API_KEY', '')

HTML = '''<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>TranscreveAI</title>
    <style>
        * { box-sizing: border-box; }
        body { font-family: Arial, sans-serif; margin: 0; background: #f5f5f5; }
        .header { background: #2c3e50; color: white; padding: 15px 20px; display: flex; justify-content: space-between; align-items: center; }
        .header h1 { margin: 0; font-size: 24px; }
        .container { display: flex; height: calc(100vh - 60px); }
        .sidebar { width: 280px; background: white; border-right: 1px solid #ddd; overflow-y: auto; padding: 15px; }
        .sidebar h3 { margin-top: 0; color: #333; }
        .file-item { padding: 10px; margin: 5px 0; background: #f8f9fa; border-radius: 5px; cursor: pointer; border: 1px solid #ddd; }
        .file-item:hover { background: #e9ecef; }
        .file-item.ativa { background: #3498db; color: white; border-color: #2980b9; }
        .main { flex: 1; padding: 20px; overflow-y: auto; }
        .box { background: white; padding: 20px; border-radius: 8px; margin-bottom: 20px; box-shadow: 0 2px 5px rgba(0,0,0,0.1); }
        .box h2 { margin-top: 0; color: #2c3e50; }
        input[type="file"] { margin: 10px 0; display: block; }
        button { padding: 10px 20px; background: #27ae60; color: white; border: none; border-radius: 5px; cursor: pointer; font-size: 14px; margin-right: 10px; }
        button:hover { background: #219a52; }
        button:disabled { background: #ccc; cursor: not-allowed; }
        button.azul { background: #3498db; }
        button.azul:hover { background: #2980b9; }
        button.vermelho { background: #e74c3c; }
        button.vermelho:hover { background: #c0392b; }
        #msg { margin: 15px 0; padding: 10px; text-align: center; border-radius: 5px; display: none; }
        .success { background: #d4edda; color: #155724; display: block; }
        .error { background: #f8d7da; color: #721c24; display: block; }
        .text-container { border: 1px solid #ddd; border-radius: 5px; overflow: hidden; }
        textarea { width: 100%; height: 400px; padding: 15px; font-size: 14px; border: none; resize: vertical; font-family: Arial, sans-serif; line-height: 1.6; }
        .toolbar { padding: 10px; background: #f8f9fa; border-bottom: 1px solid #ddd; display: flex; gap: 10px; }
        .toolbar span { color: #666; font-size: 12px; }
    </style>
</head>
<body>
    <div class="header">
        <h1>TranscreveAI</h1>
    </div>
    <div class="container">
        <div class="sidebar">
            <h3>Arquivos Transcritos</h3>
            <div id="fileList"></div>
        </div>
        <div class="main">
            <div class="box" id="uploadSection">
                <h2>Enviar Arquivo</h2>
                <input type="file" id="arquivo" accept="audio/*,video/*">
                <button onclick="enviar()">Enviar Arquivo</button>
                <button id="btnTranscrever" onclick="transcrever()" disabled>Transcrever em PT-BR</button>
                <div id="msg"></div>
            </div>
            <div class="box" id="editorSection" style="display: none;">
                <h2>Visualizar/Editar</h2>
                <div class="toolbar">
                    <button class="azul" onclick="copiarTexto()">Copiar Texto</button>
                    <button class="vermelho" onclick="deletarArquivo()">Excluir</button>
                    <span id="fileName"></span>
                </div>
                <div class="text-container">
                    <textarea id="editor"></textarea>
                </div>
                <button onclick="salvarTexto()" style="margin-top: 10px;">Salvar Alterações</button>
            </div>
        </div>
    </div>
    <script>
        let arquivoAtual = null;

        async function carregarLista() {
            const resp = await fetch('/arquivos');
            const data = await resp.json();
            const div = document.getElementById('fileList');
            if (data.arquivos.length === 0) {
                div.innerHTML = '<p style="color:#999">Nenhum arquivo</p>';
            } else {
                div.innerHTML = data.arquivos.map(a => 
                    `<div class="file-item ${arquivoAtual === a ? 'ativa' : ''}" onclick="abrirArquivo('${a}')">${a}</div>`
                ).join('');
            }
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
                mostra('Transcrição concluída!', 'success');
                arquivoEnviado = null;
                document.getElementById('btnTranscrever').disabled = true;
                document.getElementById('arquivo').value = '';
                carregarLista();
            } else {
                mostra('Erro: ' + data.erro, 'error');
                document.getElementById('btnTranscrever').disabled = false;
            }
        }

        async function abrirArquivo(nome) {
            arquivoAtual = nome;
            carregarLista();
            
            const resp = await fetch('/ler/' + nome);
            const data = await resp.json();
            
            document.getElementById('uploadSection').style.display = 'none';
            document.getElementById('editorSection').style.display = 'block';
            document.getElementById('fileName').textContent = nome;
            document.getElementById('editor').value = data.texto;
        }

        async function salvarTexto() {
            if (!arquivoAtual) return;
            
            const texto = document.getElementById('editor').value;
            const resp = await fetch('/salvar', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({nome: arquivoAtual, texto: texto})
            });
            const data = await resp.json();
            mostra(data.ok ? 'Salvo com sucesso!' : 'Erro ao salvar', data.ok ? 'success' : 'error');
        }

        async function deletarArquivo() {
            if (!arquivoAtual) return;
            if (!confirm('Excluir arquivo "' + arquivoAtual + '"?')) return;
            
            const resp = await fetch('/deletar', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({nome: arquivoAtual})
            });
            const data = await resp.json();
            if (data.ok) {
                arquivoAtual = null;
                document.getElementById('editorSection').style.display = 'none';
                document.getElementById('uploadSection').style.display = 'block';
                carregarLista();
            }
        }

        function copiarTexto() {
            const textarea = document.getElementById('editor');
            textarea.select();
            document.execCommand('copy');
            mostra('Texto copiado!', 'success');
        }

        function mostra(texto, tipo) {
            const el = document.getElementById('msg');
            el.textContent = texto;
            el.className = tipo;
        }

        let arquivoEnviado = null;
        carregarLista();
    </script>
</body>
</html>'''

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

if __name__ == '__main__':
    print('Servidor: http://localhost:5000')
    app.run(port=5000)