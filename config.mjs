// Configuração da busca. O que buscar (cargo, nível, cidade, habilidades) vem do
// perfil.json, que o app cria. Aqui ficam só os ajustes que valem para qualquer perfil.
//
// Regras dos termos (as mesmas do scan.mjs do career-ops):
//   - Maiúsculas e acentos não contam: "Estagio" casa com "Estágio".
//   - Um termo casa como trecho do texto. "word:X" exige a palavra inteira.
//     Termos de 2-3 letras (ex.: "Jr", "TI") já exigem a palavra inteira.

const ACIMA_DO_JUNIOR = [
  'Sênior', 'Senior', 'word:Sr', 'Pleno', 'word:Pl', 'Especialista', 'Coordenador', 'Coordenadora',
  'Gerente', 'Supervisor', 'Supervisora', 'Lead', 'Líder', 'Head', 'Diretor', 'Diretora', 'Staff',
  'Principal', 'Manager', 'word:II', 'word:III',
];

export default {
  maxIdadeDias: 60,        // vaga mais velha que isso é descartada
  rechecarAposDias: 30,    // URL já vista volta a aparecer depois de N dias
  maxTermos: 8,            // quantos termos (somando as profissões) vão para a Gupy e a Vagas.com
  linkedinTermos: 3,       // o LinkedIn responde 429 se forem muitos. Os primeiros são os nomes das profissões

  // Nível escolhido no app.
  //   busca: palavra somada ao termo numa 2ª busca ("vendedor" e "vendedor júnior")
  //   exigir: o título precisa ter uma destas. evitar: o título não pode ter nenhuma.
  //   bonus: +20 na nota se o título tem uma destas. linkedin: filtro f_E do LinkedIn.
  niveis: {
    qualquer: {},
    estagio: { busca: 'estágio', exigir: ['Estagi', 'word:Intern', 'Internship'], bonus: ['Estagi'], linkedin: '1' },
    junior: {
      busca: 'júnior', evitar: ACIMA_DO_JUNIOR, linkedin: '2',
      bonus: ['Júnior', 'Junior', 'word:Jr', 'Trainee', 'Aprendiz', 'Assistente', 'Auxiliar', 'Entry Level'],
    },
    pleno: {
      evitar: ['Sênior', 'Senior', 'word:Sr', 'Júnior', 'Junior', 'word:Jr', 'Estagi', 'Trainee', 'Aprendiz',
        'Gerente', 'Diretor', 'Diretora', 'Head'],
      bonus: ['Pleno', 'word:Pl'],
    },
    senior: {
      evitar: ['Júnior', 'Junior', 'word:Jr', 'Pleno', 'word:Pl', 'Estagi', 'Trainee', 'Aprendiz', 'Auxiliar', 'Assistente'],
      bonus: ['Sênior', 'Senior', 'word:Sr', 'Especialista'],
    },
  },

  // Local com um destes é descartado, a não ser que cite também Brasil, LatAm ou "Worldwide".
  foraDoBrasil: [
    'India', 'Índia', 'United States', 'Estados Unidos', 'USA', 'Canada', 'Canadá', 'Europe', 'Europa',
    'Germany', 'Alemanha', 'United Kingdom', 'UK', 'Portugal', 'Spain', 'Espanha', 'Argentina', 'Mexico',
    'México', 'Colombia', 'Colômbia', 'Chile',
  ],

  // Fontes só de tecnologia: entram quando uma das profissões (cargos.txt) é da área Tecnologia.
  tecnologia: {
    github: ['frontendbr/vagas', 'backend-br/vagas'],     // issues abertas
    programathor: ['jobs?expertise=Júnior', 'jobs-javascript', 'jobs-react', 'jobs-node-js', 'jobs-typescript'],
    remotive: ['software-dev'],                          // vagas remotas do mundo todo
    greenhouse: {                                        // empresas com ATS público: nome -> slug
      QuintoAndar: 'quintoandar',
      Stone: 'stone',
      'C6 Bank': 'c6bank',
      Inter: 'inter',
      'Wildlife Studios': 'wildlifestudios',
    },
    lever: { dLocal: 'dlocal' },
  },
};
