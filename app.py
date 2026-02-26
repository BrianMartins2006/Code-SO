from flask import Flask, render_template, jsonify, request
import uuid

app = Flask(__name__)

# --- MODELS ---
class Hardware:
    def __init__(self):
        self.cpu_uso = 0
        self.ram_total = 2048
        self.ram_em_uso = 0
        self.arquivos_hd = []

class GerenciadorMemoria:
    def alocar(self, hardware, mb):
        if (hardware.ram_em_uso + mb) <= hardware.ram_total:
            hardware.ram_em_uso += mb
            return True
        return False

class GerenciadorProcessos:
    def __init__(self):
        self.lista = []
    
    def adicionar(self, nome, ram):
        novo = {"id": str(uuid.uuid4())[:5], "nome": nome, "ram": ram}
        self.lista.append(novo)
        return novo

class GerenciadorArquivos:
    def salvar_log(self, hardware, mensagem):
        hardware.arquivos_hd.append(mensagem)
        with open("log_sistema.txt", "a") as f:
            f.write(mensagem + "\n")

class Kernel:
    _instance = None
    def __new__(cls):
        if not cls._instance:
            cls._instance = super(Kernel, cls).__new__(cls)
            cls._instance.hardware = Hardware()
            cls._instance.mem = GerenciadorMemoria()
            cls._instance.proc = GerenciadorProcessos()
            cls._instance.arquivos = GerenciadorArquivos()
        return cls._instance

    def atualizar_cpu(self):
        # Lógica dinâmica: 10% por processo + bônus se RAM estiver > 80%
        uso_base = len(self.proc.lista) * 10
        bonus_estresse = 20 if (self.hardware.ram_em_uso / self.hardware.ram_total) > 0.8 else 0
        self.hardware.cpu_uso = min(100, uso_base + bonus_estresse)

    def receber_requisicao(self, nome_app, ram_pedida):
        if ram_pedida > self.hardware.ram_total:
            return {"status": "erro", "msg": "Processo maior que a RAM total!"}

        if self.mem.alocar(self.hardware, ram_pedida):
            p = self.proc.adicionar(nome_app, ram_pedida)
            self.atualizar_cpu()
            self.arquivos.salvar_log(self.hardware, f"Executando: {nome_app} (PID: {p['id']})")
            
            alerta = "memoria_critica" if (self.hardware.ram_em_uso / self.hardware.ram_total) >= 0.85 else "status_ok"
            return {"status": "sucesso", "processo": p, "alerta": alerta}
        return {"status": "erro", "msg": "Memória Insuficiente!"}
    
    def finalizar_processo(self, p_id):
        for p in self.proc.lista:
            if p['id'] == p_id:
                self.hardware.ram_em_uso -= p['ram']
                self.proc.lista.remove(p)
                self.atualizar_cpu() # Recalcula para diminuir o uso
                self.arquivos.salvar_log(self.hardware, f"Encerrado: PID {p_id}")
                return True
        return False

so = Kernel()

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/status')
def status():
    porcentagem = (so.hardware.ram_em_uso / so.hardware.ram_total) * 100
    return jsonify({
        "cpu": so.hardware.cpu_uso,
        "ram_usada": so.hardware.ram_em_uso,
        "ram_total": so.hardware.ram_total,
        "ram_porcentagem": porcentagem,
        "processos": so.proc.lista,
        "logs": so.hardware.arquivos_hd[-5:]
    })

@app.route('/api/executar', methods=['POST'])
def executar():
    dados = request.json
    return jsonify(so.receber_requisicao(dados['nome'], int(dados['ram'])))

@app.route('/api/finalizar/<p_id>', methods=['DELETE'])
def finalizar(p_id):
    return jsonify({"sucesso": so.finalizar_processo(p_id)})

if __name__ == '__main__':
    app.run(debug=True)