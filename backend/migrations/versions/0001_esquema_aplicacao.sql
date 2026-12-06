CREATE TABLE IF NOT EXISTS configuracao_sistema (
	chave VARCHAR(100) NOT NULL,
	valor TEXT NOT NULL,
	PRIMARY KEY (chave)
);

CREATE TABLE IF NOT EXISTS comentario_processo (
	id_comentario BIGINT GENERATED ALWAYS AS IDENTITY,
	id_processo BIGINT NOT NULL,
	id_usuario BIGINT,
	conteudo TEXT NOT NULL,
	criado_em TIMESTAMP WITH TIME ZONE NOT NULL,
	editado_em TIMESTAMP WITH TIME ZONE,
	excluido_em TIMESTAMP WITH TIME ZONE,
	PRIMARY KEY (id_comentario),
	FOREIGN KEY(id_processo) REFERENCES processo (id_processo) ON DELETE RESTRICT,
	FOREIGN KEY(id_usuario) REFERENCES usuario (id_usuario) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS ix_comentario_processo_criado_em ON comentario_processo (criado_em);

CREATE INDEX IF NOT EXISTS ix_comentario_processo_data ON comentario_processo (id_processo, criado_em);

CREATE INDEX IF NOT EXISTS ix_comentario_processo_id_processo ON comentario_processo (id_processo);

CREATE TABLE IF NOT EXISTS email_outbox (
	id_email BIGINT GENERATED ALWAYS AS IDENTITY,
	destinatario VARCHAR(255) NOT NULL,
	assunto VARCHAR(255) NOT NULL,
	corpo TEXT NOT NULL,
	categoria VARCHAR(50) NOT NULL,
	id_processo BIGINT,
	status VARCHAR(30) NOT NULL,
	tentativas INTEGER NOT NULL,
	proxima_tentativa TIMESTAMP WITH TIME ZONE NOT NULL,
	criado_em TIMESTAMP WITH TIME ZONE NOT NULL,
	enviado_em TIMESTAMP WITH TIME ZONE,
	ultimo_erro TEXT,
	PRIMARY KEY (id_email),
	FOREIGN KEY(id_processo) REFERENCES processo (id_processo) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS ix_email_outbox_id_processo ON email_outbox (id_processo);

CREATE INDEX IF NOT EXISTS ix_email_outbox_proxima_tentativa ON email_outbox (proxima_tentativa);

CREATE INDEX IF NOT EXISTS ix_email_outbox_status ON email_outbox (status);

CREATE INDEX IF NOT EXISTS ix_email_outbox_status_next ON email_outbox (status, proxima_tentativa);

CREATE TABLE IF NOT EXISTS modelo_peticao (
	id_modelo BIGINT GENERATED ALWAYS AS IDENTITY,
	nome VARCHAR(150) NOT NULL,
	tipo VARCHAR(100) NOT NULL,
	conteudo JSON NOT NULL,
	ativo BOOLEAN NOT NULL,
	criado_por BIGINT,
	criado_em TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id_modelo),
	CONSTRAINT modelo_peticao_nome_key UNIQUE (nome),
	FOREIGN KEY(criado_por) REFERENCES usuario (id_usuario) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS notificacao_interna (
	id_notificacao BIGINT GENERATED ALWAYS AS IDENTITY,
	id_usuario BIGINT NOT NULL,
	id_processo BIGINT,
	categoria VARCHAR(50) NOT NULL,
	titulo VARCHAR(200) NOT NULL,
	mensagem TEXT NOT NULL,
	chave_deduplicacao VARCHAR(200),
	criado_em TIMESTAMP WITH TIME ZONE NOT NULL,
	lida_em TIMESTAMP WITH TIME ZONE,
	PRIMARY KEY (id_notificacao),
	CONSTRAINT notificacao_interna_dedupe_key UNIQUE (id_usuario, chave_deduplicacao),
	FOREIGN KEY(id_usuario) REFERENCES usuario (id_usuario) ON DELETE CASCADE,
	FOREIGN KEY(id_processo) REFERENCES processo (id_processo) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS ix_notificacao_interna_criado_em ON notificacao_interna (criado_em);

CREATE INDEX IF NOT EXISTS ix_notificacao_interna_id_processo ON notificacao_interna (id_processo);

CREATE INDEX IF NOT EXISTS ix_notificacao_interna_id_usuario ON notificacao_interna (id_usuario);

CREATE INDEX IF NOT EXISTS ix_notificacao_interna_usuario_leitura ON notificacao_interna (id_usuario, lida_em, criado_em);

CREATE TABLE IF NOT EXISTS token_verificacao_usuario (
	id_token BIGINT GENERATED ALWAYS AS IDENTITY,
	id_usuario BIGINT NOT NULL,
	tipo VARCHAR(30) NOT NULL,
	token_hash VARCHAR(64) NOT NULL,
	expira_em TIMESTAMP WITH TIME ZONE NOT NULL,
	criado_em TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id_token),
	CONSTRAINT token_verificacao_usuario_token_hash_key UNIQUE (token_hash),
	FOREIGN KEY(id_usuario) REFERENCES usuario (id_usuario) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS ix_token_verificacao_usuario_id_usuario ON token_verificacao_usuario (id_usuario);

CREATE TABLE IF NOT EXISTS peticao_revisor (
	id_peticao BIGINT NOT NULL,
	id_usuario BIGINT NOT NULL,
	atribuido_por BIGINT,
	atribuido_em TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id_peticao),
	FOREIGN KEY(id_peticao) REFERENCES peticao (id_peticao) ON DELETE CASCADE,
	FOREIGN KEY(id_usuario) REFERENCES usuario (id_usuario) ON DELETE CASCADE,
	FOREIGN KEY(atribuido_por) REFERENCES usuario (id_usuario) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS ix_peticao_revisor_id_usuario ON peticao_revisor (id_usuario);

CREATE TABLE IF NOT EXISTS prazo_lembrete (
	id_lembrete BIGINT GENERATED ALWAYS AS IDENTITY,
	id_prazo BIGINT NOT NULL,
	id_usuario BIGINT,
	tipo VARCHAR(30) NOT NULL,
	data_referencia DATE NOT NULL,
	criado_em TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id_lembrete),
	FOREIGN KEY(id_prazo) REFERENCES prazo (id_prazo) ON DELETE CASCADE,
	FOREIGN KEY(id_usuario) REFERENCES usuario (id_usuario) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS ix_prazo_lembrete_id_prazo ON prazo_lembrete (id_prazo);

CREATE UNIQUE INDEX IF NOT EXISTS uq_prazo_lembrete_destinatario ON prazo_lembrete (id_prazo, tipo, data_referencia, id_usuario);

CREATE TABLE IF NOT EXISTS sugestao_prazo (
	id_sugestao BIGINT GENERATED ALWAYS AS IDENTITY,
	id_processo BIGINT NOT NULL,
	chave_evento VARCHAR(64) NOT NULL,
	texto_fonte TEXT NOT NULL,
	data_publicacao TIMESTAMP WITH TIME ZONE,
	fonte VARCHAR(30) NOT NULL,
	fonte_url TEXT,
	status VARCHAR(20) NOT NULL,
	criado_em TIMESTAMP WITH TIME ZONE NOT NULL,
	revisado_em TIMESTAMP WITH TIME ZONE,
	revisado_por BIGINT,
	id_prazo BIGINT,
	PRIMARY KEY (id_sugestao),
	CONSTRAINT sugestao_prazo_evento_key UNIQUE (id_processo, chave_evento),
	FOREIGN KEY(id_processo) REFERENCES processo (id_processo) ON DELETE CASCADE,
	FOREIGN KEY(revisado_por) REFERENCES usuario (id_usuario) ON DELETE SET NULL,
	FOREIGN KEY(id_prazo) REFERENCES prazo (id_prazo) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS ix_sugestao_prazo_id_processo ON sugestao_prazo (id_processo);

CREATE INDEX IF NOT EXISTS ix_sugestao_prazo_process_status ON sugestao_prazo (id_processo, status);

CREATE INDEX IF NOT EXISTS ix_sugestao_prazo_status ON sugestao_prazo (status);

CREATE TABLE IF NOT EXISTS versao_peticao (
	id_versao BIGINT GENERATED ALWAYS AS IDENTITY,
	id_peticao BIGINT NOT NULL,
	numero_versao BIGINT NOT NULL,
	conteudo TEXT NOT NULL,
	id_usuario BIGINT,
	data_versao TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id_versao),
	CONSTRAINT versao_peticao_numero_key UNIQUE (id_peticao, numero_versao),
	FOREIGN KEY(id_peticao) REFERENCES peticao (id_peticao) ON DELETE CASCADE,
	FOREIGN KEY(id_usuario) REFERENCES usuario (id_usuario) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS ix_versao_peticao_id_peticao ON versao_peticao (id_peticao);

CREATE TABLE IF NOT EXISTS peticao_comentario (
	id_comentario BIGINT GENERATED ALWAYS AS IDENTITY,
	id_peticao BIGINT NOT NULL,
	id_versao BIGINT NOT NULL,
	id_usuario BIGINT,
	conteudo TEXT NOT NULL,
	criado_em TIMESTAMP WITH TIME ZONE NOT NULL,
	editado_em TIMESTAMP WITH TIME ZONE,
	resolvido_em TIMESTAMP WITH TIME ZONE,
	resolvido_por BIGINT,
	excluido_em TIMESTAMP WITH TIME ZONE,
	PRIMARY KEY (id_comentario),
	FOREIGN KEY(id_peticao) REFERENCES peticao (id_peticao) ON DELETE CASCADE,
	FOREIGN KEY(id_versao) REFERENCES versao_peticao (id_versao) ON DELETE CASCADE,
	FOREIGN KEY(id_usuario) REFERENCES usuario (id_usuario) ON DELETE SET NULL,
	FOREIGN KEY(resolvido_por) REFERENCES usuario (id_usuario) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS ix_peticao_comentario_id_peticao ON peticao_comentario (id_peticao);

CREATE INDEX IF NOT EXISTS ix_peticao_comentario_id_versao ON peticao_comentario (id_versao);

CREATE INDEX IF NOT EXISTS ix_peticao_comentario_versao_data ON peticao_comentario (id_versao, criado_em);

CREATE TABLE IF NOT EXISTS peticao_protocolo (
	id_protocolo BIGINT GENERATED ALWAYS AS IDENTITY,
	id_peticao BIGINT NOT NULL,
	id_usuario BIGINT,
	id_documento_comprovante BIGINT,
	numero_protocolo VARCHAR(200),
	tribunal VARCHAR(120) NOT NULL,
	protocolado_em TIMESTAMP WITH TIME ZONE NOT NULL,
	observacao TEXT,
	registrado_em TIMESTAMP WITH TIME ZONE NOT NULL,
	PRIMARY KEY (id_protocolo),
	FOREIGN KEY(id_peticao) REFERENCES peticao (id_peticao) ON DELETE CASCADE,
	FOREIGN KEY(id_usuario) REFERENCES usuario (id_usuario) ON DELETE SET NULL,
	FOREIGN KEY(id_documento_comprovante) REFERENCES documento (id_documento) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS ix_peticao_protocolo_id_peticao ON peticao_protocolo (id_peticao);

ALTER TABLE public.usuario ALTER COLUMN email DROP NOT NULL;

ALTER TABLE public.usuario ADD COLUMN IF NOT EXISTS email_verificado BOOLEAN NOT NULL DEFAULT FALSE;

ALTER TABLE public.usuario ADD COLUMN IF NOT EXISTS username VARCHAR(80);

ALTER TABLE public.usuario ADD COLUMN IF NOT EXISTS token_version INTEGER NOT NULL DEFAULT 0;

ALTER TABLE public.processo ADD COLUMN IF NOT EXISTS tribunal VARCHAR(120) NOT NULL DEFAULT 'desconhecido';

ALTER TABLE public.processo ADD COLUMN IF NOT EXISTS tribunal_alias VARCHAR(20);

ALTER TABLE public.processo ADD COLUMN IF NOT EXISTS dados_json JSON NOT NULL DEFAULT '{}'::json;

ALTER TABLE public.processo ADD COLUMN IF NOT EXISTS triagem_json JSON NOT NULL DEFAULT '{}'::json;

ALTER TABLE public.processo ADD COLUMN IF NOT EXISTS criado_por VARCHAR(200) NOT NULL DEFAULT '';

ALTER TABLE public.processo ADD COLUMN IF NOT EXISTS criado_em TIMESTAMPTZ NOT NULL DEFAULT now();

ALTER TABLE public.processo ADD COLUMN IF NOT EXISTS atualizado_em TIMESTAMPTZ NOT NULL DEFAULT now();

ALTER TABLE public.linha_tempo ADD COLUMN IF NOT EXISTS dados_json JSON NOT NULL DEFAULT '{}'::json;

ALTER TABLE public.auditoria ADD COLUMN IF NOT EXISTS dados_json JSON NOT NULL DEFAULT '{}'::json;

ALTER TABLE public.comentario_processo ADD COLUMN IF NOT EXISTS editado_em TIMESTAMPTZ;

ALTER TABLE public.comentario_processo ADD COLUMN IF NOT EXISTS excluido_em TIMESTAMPTZ;

ALTER TABLE public.prazo_lembrete DROP CONSTRAINT IF EXISTS prazo_lembrete_idempotente_key;

CREATE UNIQUE INDEX IF NOT EXISTS uq_prazo_lembrete_destinatario ON public.prazo_lembrete (id_prazo, tipo, data_referencia, id_usuario);

ALTER TABLE public.peticao ALTER COLUMN id_usuario DROP NOT NULL;

ALTER TABLE public.peticao ADD COLUMN IF NOT EXISTS nome VARCHAR(150);

ALTER TABLE public.prazo ALTER COLUMN id_usuario DROP NOT NULL;

ALTER TABLE public.peticao DROP CONSTRAINT IF EXISTS peticao_id_usuario_fkey;

ALTER TABLE public.peticao ADD CONSTRAINT peticao_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES public.usuario(id_usuario) ON DELETE SET NULL;

ALTER TABLE public.prazo DROP CONSTRAINT IF EXISTS prazo_id_usuario_fkey;

ALTER TABLE public.prazo ADD CONSTRAINT prazo_id_usuario_fkey FOREIGN KEY (id_usuario) REFERENCES public.usuario(id_usuario) ON DELETE SET NULL;

DO $$ BEGIN
        IF EXISTS (
            SELECT 1 FROM information_schema.columns
            WHERE table_schema = 'public'
              AND table_name = 'modelo_peticao'
              AND column_name = 'conteudo'
              AND data_type = 'text'
        ) THEN
            ALTER TABLE public.modelo_peticao
            ALTER COLUMN conteudo TYPE JSON
            USING json_build_object(
                'type', 'doc',
                'content', json_build_array(json_build_object(
                    'type', 'paragraph',
                    'content', json_build_array(json_build_object(
                        'type', 'text',
                        'text', conteudo
                    ))
                ))
            );
        END IF;
    END $$;

CREATE INDEX IF NOT EXISTS ix_prazo_status_vencimento_id ON public.prazo (status, data_vencimento, id_prazo);

CREATE UNIQUE INDEX IF NOT EXISTS uq_usuario_email_lower ON public.usuario (lower(email));

CREATE UNIQUE INDEX IF NOT EXISTS uq_usuario_username_lower ON public.usuario (lower(username)) WHERE username IS NOT NULL;
