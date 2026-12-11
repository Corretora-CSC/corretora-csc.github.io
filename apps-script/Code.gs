// Site da Corretora CSC: recebe pedidos de dossiê e mensagens de negociação.
// Arquivo gerado por src/build.py (não editar à mão). Publicar como app da Web:
// executar como "Eu" (conta do Sandoval) e acesso "Qualquer pessoa".
const TO = 'sandovalcarvalho10@gmail.com';
const CC = 'leoimpelizieri@gmail.com';
const SITE = 'https://corretora-csc.github.io/';
const PERSON = 'Sandoval Carvalho';
const PHONE = '+55 (31) 99236-5122';
const FUSO = 'America/Sao_Paulo';
const MAX_BOAS_VINDAS_DIA = 40;   // limite diário de e-mails de boas-vindas
const ASSETS = {
  "curionopolis": {
    "pt": "Projeto Curionópolis",
    "en": "Curionópolis Project",
    "em": "no",
    "de": "do",
    "url": "https://corretora-csc.github.io/dossie/curionopolis/"
  },
  "cavalcante": {
    "pt": "Projeto Cavalcante",
    "en": "Cavalcante Project",
    "em": "no",
    "de": "do",
    "url": "https://corretora-csc.github.io/dossie/cavalcante/"
  },
  "trairao": {
    "pt": "Projeto Trairão I",
    "en": "Trairão I Project",
    "em": "no",
    "de": "do",
    "url": "https://corretora-csc.github.io/dossie/trairao/"
  },
  "sofia": {
    "pt": "Projeto Sofia",
    "en": "Sofia Project",
    "em": "no",
    "de": "do",
    "url": "https://corretora-csc.github.io/dossie/sofia/"
  },
  "magnetita": {
    "pt": "Mineração de Magnetita no Quadrilátero",
    "en": "Iron Quadrangle Magnetite Mine",
    "em": "na",
    "de": "da",
    "url": "https://corretora-csc.github.io/dossie/magnetita/"
  },
  "sao-jorge": {
    "pt": "Projeto São Jorge",
    "en": "São Jorge Project",
    "em": "no",
    "de": "do",
    "url": "https://corretora-csc.github.io/dossie/sao-jorge/"
  },
  "mina-das-flores": {
    "pt": "Mina das Flores",
    "en": "Mina das Flores",
    "em": "na",
    "de": "da",
    "url": "https://corretora-csc.github.io/dossie/mina-das-flores/"
  },
  "queluzito": {
    "pt": "Projeto Manganês Queluzito",
    "en": "Queluzito Manganese Project",
    "em": "no",
    "de": "do",
    "url": "https://corretora-csc.github.io/dossie/queluzito/"
  },
  "fazenda-tres-marias": {
    "pt": "Fazenda Três Marias",
    "en": "Três Marias Farm",
    "em": "na",
    "de": "da",
    "url": "https://corretora-csc.github.io/dossie/fazenda-tres-marias/"
  }
};

function doGet() {
  return json_({ ok: true, servico: 'Formulários do site da CSC' });
}

function doPost(e) {
  const p = (e && e.parameter) || {};
  if (p._honey) return json_({ ok: true });
  const a = ASSETS[p.slug];
  const email = String(p.email || '').trim().toLowerCase().slice(0, 200);
  if (!a || !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email)) return json_({ ok: false, erro: 'dados' });
  const tipo = p.tipo === 'negociacao' ? 'negociacao' : 'dossie';
  const f = k => String(p[k] || '').trim().slice(0, k === 'mensagem' ? 4000 : 200);
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);
  try {
    const ss = planilha_();
    const hoje = Utilities.formatDate(new Date(), FUSO, 'yyyy-MM-dd');
    let boasVindas = 'não';
    if (tipo === 'dossie' && podeBoasVindas_(ss, email, hoje)) {
      enviarBoasVindas_(email, a);
      ss.getSheetByName('Boas-vindas').appendRow([hoje, email]);
      boasVindas = 'sim';
    }
    ss.getSheetByName('Contatos').appendRow([new Date(), tipo === 'dossie' ? 'Abriu o dossiê' : 'Quer negociar', a.pt, email,
      f('nome'), f('telefone'), f('empresa'), f('mensagem'), f('idioma'), f('pagina'), boasVindas]);
    avisar_(tipo, a, email, f, boasVindas);
  } finally {
    lock.releaseLock();
  }
  return json_({ ok: true });
}

function avisar_(tipo, a, email, f, boasVindas) {
  const assunto = (tipo === 'dossie' ? 'CSC site: dossiê aberto, ' : 'CSC site: negociação, ') + a.pt;
  const linhas = [
    tipo === 'dossie' ? 'Uma pessoa deixou o e-mail e abriu o dossiê.' : 'Uma pessoa quer avançar na negociação.',
    '',
    'Ativo: ' + a.pt,
    'E-mail: ' + email,
  ];
  if (f('nome')) linhas.push('Nome: ' + f('nome'));
  if (f('telefone')) linhas.push('Telefone: ' + f('telefone'));
  if (f('empresa')) linhas.push('Empresa: ' + f('empresa'));
  if (f('mensagem')) linhas.push('', 'Mensagem:', f('mensagem'), '');
  linhas.push('Idioma do site: ' + (f('idioma') || '?'));
  linhas.push('Página: ' + (f('pagina') || SITE));
  if (tipo === 'dossie') linhas.push('E-mail de boas-vindas enviado: ' + boasVindas);
  linhas.push('', 'Responda este e-mail para falar direto com a pessoa.');
  MailApp.sendEmail({ to: TO, cc: CC, replyTo: email, name: 'Site CSC', subject: assunto, body: linhas.join('\n') });
}

function enviarBoasVindas_(email, a) {
  const assunto = 'CSC · Dossiê ' + a.de + ' ' + a.pt + ' / ' + a.en + ' dossier';
  const corpo = [
    'Olá!',
    'Obrigado pelo interesse ' + a.em + ' ' + a.pt + '. O dossiê completo está liberado para você: ' + a.url,
    'Para avançar na negociação, responda este e-mail ou fale com ' + PERSON + ' pelo ' + PHONE + ' (WhatsApp). Podemos conversar em português ou em inglês.',
    '',
    'Hello!',
    'Thank you for your interest in the ' + a.en + '. The full dossier is available to you here: ' + a.url,
    'To move forward, just reply to this email or contact ' + PERSON + ' at ' + PHONE + ' (WhatsApp). We can talk in English or Portuguese.',
    '',
    'Corretora CSC · ' + SITE,
  ].join('\n');
  MailApp.sendEmail({ to: email, replyTo: TO, name: 'Corretora CSC', subject: assunto, body: corpo });
}

function podeBoasVindas_(ss, email, hoje) {
  if (MailApp.getRemainingDailyQuota() < 5) return false;
  const rows = ss.getSheetByName('Boas-vindas').getDataRange().getValues();
  let hojeTotal = 0;
  for (const r of rows) {
    const d = r[0] instanceof Date ? Utilities.formatDate(r[0], FUSO, 'yyyy-MM-dd') : String(r[0]);
    if (d !== hoje) continue;
    hojeTotal++;
    if (String(r[1]).toLowerCase() === email) return false;
  }
  return hojeTotal < MAX_BOAS_VINDAS_DIA;
}

function planilha_() {
  const props = PropertiesService.getScriptProperties();
  const id = props.getProperty('PLANILHA');
  if (id) return SpreadsheetApp.openById(id);
  const ss = SpreadsheetApp.create('CSC · Contatos do site');
  const c = ss.getSheets()[0];
  c.setName('Contatos');
  c.appendRow(['Data', 'Tipo', 'Ativo', 'E-mail', 'Nome', 'Telefone', 'Empresa', 'Mensagem', 'Idioma', 'Página', 'Boas-vindas']);
  c.setFrozenRows(1);
  const b = ss.insertSheet('Boas-vindas');
  b.appendRow(['Dia', 'E-mail']);
  props.setProperty('PLANILHA', ss.getId());
  return ss;
}

function json_(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}

// Rode esta função uma vez no editor para autorizar e criar a planilha.
function configurar() {
  const ss = planilha_();
  Logger.log('Planilha: ' + ss.getUrl());
  Logger.log('Cota de e-mails restante hoje: ' + MailApp.getRemainingDailyQuota());
}
