import os
import unittest

from sqlalchemy import create_engine, select, text

from app.modulos.processos.models import EmailOutboxDB


POSTGRES_URL = os.getenv("SINDCOMB_TEST_POSTGRES_URL")


@unittest.skipUnless(POSTGRES_URL, "Requer o PostgreSQL efêmero com a conta legada do CI.")
class TestPostgreSQLUpgrade(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(POSTGRES_URL)
        self.addCleanup(self.engine.dispose)

    def test_upgrade_preserva_conta_legada_e_aplica_extensoes(self):
        with self.engine.connect() as connection:
            conta = connection.execute(text("""
                SELECT nome, token_version, email_verificado FROM usuario
                WHERE email = 'legado@example.test'
            """)).one()
            self.assertEqual(tuple(conta), ("Conta legada de teste", 0, False))
            self.assertEqual(
                connection.scalar(text("SELECT count(*) FROM administrador")), 1
            )
            self.assertTrue(connection.scalar(text("SELECT to_regclass('public.email_outbox') IS NOT NULL")))
            self.assertTrue(connection.scalar(text("""
                SELECT EXISTS (
                    SELECT 1 FROM pg_constraint
                    WHERE conname = 'prazo_id_usuario_fkey'
                      AND conrelid = 'public.prazo'::regclass
                      AND confdeltype = 'n'
                )
            """)))

    def test_fila_pula_mensagem_reservada_por_outro_worker(self):
        with self.engine.begin() as connection:
            ids = connection.execute(text("""
                INSERT INTO email_outbox
                    (destinatario, assunto, corpo, categoria, status, tentativas,
                     proxima_tentativa, criado_em)
                VALUES
                    ('fila@example.test', 'teste', '', 'teste', 'pendente', 0, now(), now()),
                    ('fila@example.test', 'teste', '', 'teste', 'pendente', 0, now(), now())
                RETURNING id_email
            """)).scalars().all()
        primeiro, segundo = sorted(ids)
        try:
            consulta = (
                select(EmailOutboxDB.id_email)
                .where(EmailOutboxDB.id_email.in_(ids))
                .order_by(EmailOutboxDB.id_email)
                .with_for_update(skip_locked=True)
                .limit(1)
            )
            with self.engine.begin() as worker_a, self.engine.begin() as worker_b:
                self.assertEqual(worker_a.scalar(consulta), primeiro)
                self.assertEqual(worker_b.scalar(consulta), segundo)
        finally:
            with self.engine.begin() as connection:
                connection.execute(EmailOutboxDB.__table__.delete().where(EmailOutboxDB.id_email.in_(ids)))
