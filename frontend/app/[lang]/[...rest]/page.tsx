import { notFound } from "next/navigation";

// Endereço desconhecido cai aqui para o 404 sair com cabeçalho e rodapé.
export default function Rest() {
  notFound();
}
