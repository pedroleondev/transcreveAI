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
    <title>Transcritor</title>
    <style>
        body { font-family: Arial; max-width: 600px; margin: 50px auto; padding: 20px; background: #f0f0f0; }
        .box { background: white; padding: 20px; border-radius: 8px; margin-bottom: 15px; }
        h1 { text-align: center; color: #333; }
        input[type="file"] { margin: 10px 0; }
        button { padding: 12px; background: #27ae60; color: white; border: none; border-radius: 5px; cursor: pointer; width: 100%; font-size: 16px; }
        button:disabled { background: #ccc; }
        #msg { margin: 15px 0; padding: 10px; text-align: center; }
        .success { background: #d4edda; color: #155724; }
        .error { background: #f8d7da; color: #721c24; }
        ul { list-style: none; padding: 0; }
        li { padding: 8px; margin: 5px 0; background: #f5f5f5; }
        a { color: #0066cc; }
    </style>
</head>
<body>
    <h1>Transcritor de Áudio/Vídeo</h1>
    <div class="box">
        <h3>1. Escolha o arquivo</h3>
        <input type="file" id="arquivo" accept="audio/*,video/*">
        <button onclick="enviar()">Enviar Arquivo</button>
    </div>
    <div class="box">
        <h3>2. Transcrever</h3>
        <button id="btnTranscrever" onclick="transcrever()" disabled>Transcrever em PT-BR</button>
    </div>
    <div id="msg"></div>
    <div class="box">
        <h3>Arquivos Transcritos</h3>
        <ul id="lista"></ul>
    </div>
    <script>
        let arquivoEnviado = null;
        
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
                listaArquivos();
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
        
        async function listaArquivos() {
            const resp = await fetch('/arquivos');
            const data = await resp.json();
            document.getElementById('lista').innerHTML = data.arquivos.map(a => 
                `<li><a href="/visualizar/${a}" target="_blank">${a}</a></li>`
            ).join('') || '<li>Nenhum arquivo</li>';
        }
        
        listaArquivos();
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

@app.route('/visualizar/<nome>')
def visualizar(nome):
    return send_from_directory(UPLOAD_FOLDER, nome, mimetype='text/plain')

if __name__ == '__main__':
    print('Servidor: http://localhost:5000')
    app.run(port=5000)