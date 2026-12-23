/** @type {import('next').NextConfig} */
const nextConfig = {
  // Só a imagem Docker usa a saída standalone; `npm start` precisa da normal.
  output: process.env.NEXT_OUTPUT === "standalone" ? "standalone" : undefined,
};

export default nextConfig;
