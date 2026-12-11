import "server-only";
import { Pool } from "pg";

// Conexão direta com o Postgres, usada na busca de produtos.
export const pool = new Pool({
  connectionString: process.env.DATABASE_URL,
  max: 5,
});
