// Marcadores do 3D. g = grupo (fora, cozinha, dentro); p = posição no modelo; v = vista onde aparece melhor;
// foto = arquivo em img/; ir = botão que leva a outra vista.
export const MARCADORES = [
  { g: 'cozinha', nome: 'Pia de inox', p: [1.1, 1.08, 0.58], foto: 'cozinha', txt: 'Cuba de inox embutida na bancada, com água quente e fria.' },
  { g: 'cozinha', nome: 'Fogão de 2 bocas', p: [1.08, 1.1, 0.08], foto: 'cozinha', txt: 'Embutido na bancada, ao lado da pia.' },
  { g: 'cozinha', nome: 'Forno', p: [1.15, 1.44, -0.4], foto: 'cozinha-geladeira', txt: 'Fica na prateleira em cima da geladeira.' },
  { g: 'cozinha', nome: 'Geladeira 12 V', p: [1.27, 0.93, -0.44], foto: 'cozinha-geladeira', txt: 'Funciona na mesma tensão da bateria do trailer.' },
  { g: 'cozinha', nome: 'Armários de cima', p: [1.1, 1.48, 0.35], foto: 'cozinha', txt: 'Duas portas para mantimentos e louça.' },
  { g: 'cozinha', nome: 'Gabinete e gaveta', p: [1.29, 0.84, 0.42], foto: 'cozinha', txt: 'Portas e gaveta embaixo da bancada.' },

  { g: 'dentro', nome: 'Cama', p: [0.3, 1.0, 0.25], foto: 'cama', txt: 'Estofada, em L. O trailer acomoda até 3 pessoas.' },
  { g: 'dentro', nome: 'Ar-condicionado', p: [-0.72, 1.42, 0.1], foto: 'cama', txt: 'Split na parede da frente. A condensadora fica no compartimento externo.' },
  { g: 'dentro', nome: 'Climatizador', p: [0.2, 1.98, 0], foto: 'cama', teto: 1, txt: 'Aparelho de teto, com os controles do lado de dentro.' },
  { g: 'dentro', nome: 'Claraboia', p: [-0.62, 1.93, 0], foto: 'cama', teto: 1, txt: 'Luz natural e ventilação pelo teto.' },
  { g: 'dentro', nome: 'Janela', p: [-0.37, 1.3, 0.82], foto: 'cama', txt: 'Com tela de mosquiteiro.' },
  { g: 'dentro', nome: 'Armários aéreos', p: [0.5, 1.55, 0.12], foto: 'baus', txt: 'Três portas que abrem para cima, com amortecedor.' },
  { g: 'dentro', nome: 'Baús sob a cama', p: [-0.3, 0.6, -0.12], foto: 'baus', txt: 'O estrado levanta e libera espaço para bagagem.' },
  { g: 'dentro', nome: 'Inversor e bateria', p: [0.13, 0.52, -0.52], foto: 'bateria-inversor', txt: 'Central GW 4.000 TCI, com inversor de 3.000 W, e bateria Moura Solar sob o estofado.' },
  { g: 'dentro', nome: 'Medidor solar', p: [0.13, 0.67, -0.22], foto: 'bateria-inversor', txt: 'Visor remoto do controlador dos painéis solares.' },

  { g: 'fora', nome: 'Painéis solares', p: [-0.55, 2.52, 0.5], v: 'inicio', foto: 'teto-solar', txt: 'Dois painéis ao longo do teto, um de cada lado, com controlador MPPT de 20 A.' },
  { g: 'fora', nome: 'Ducha externa', p: [1.04, 1.12, 0.965], v: 'inicio', foto: 'traseira-janela', txt: 'Fica na caixinha preta com chave, do lado oposto ao da porta. O trailer tem água quente e fria.' },
  { g: 'fora', nome: 'Compartimento da frente', p: [-1.74, 0.8, 0], v: 'inicio', foto: 'compartimento-frente', txt: 'Guarda o aquecedor de água Lorenzetti, o gás e a condensadora do ar.' },
  { g: 'fora', nome: 'Janela lateral', p: [-0.37, 1.3, 0.96], v: 'inicio', foto: 'traseira-janela', txt: 'Abre para fora e tem tela de mosquiteiro.' },
  { g: 'fora', nome: 'Engate e roda de apoio', p: [-2.3, 0.44, 0.02], v: 'inicio', foto: 'frente', txt: 'A roda ajuda a manobrar o trailer solto do carro.' },
  { g: 'fora', nome: 'Porta', p: [-0.42, 0.82, -0.97], v: 'porta', foto: 'porta-escada', ir: ['interior', 'Entrar no trailer'], txt: 'Porta importada, com janela.' },
  { g: 'fora', nome: 'Toldo', p: [-0.35, 2.2, -1.09], v: 'porta', foto: 'porta-escada', txt: 'Tem cerca de 2 metros, do lado da porta. Fica enrolado na capa durante a viagem.' },
  { g: 'fora', nome: 'Rack e escada', p: [-1.17, 1.12, -0.8], v: 'porta', foto: 'porta-escada', txt: 'Escada fixa de acesso ao rack do teto.' },
  { g: 'fora', nome: 'Luz externa', p: [0, 1.8, -0.97], v: 'porta', foto: 'traseira-porta', txt: 'Ilumina a área da porta e do toldo.' },
  { g: 'fora', nome: 'Tampa da cozinha', p: [1.31, 1.35, 0], v: 'traseira', foto: 'traseira-janela', ir: ['cozinha', 'Abrir a cozinha'], txt: 'A traseira levanta com amortecedores e vira cobertura.' },
];
