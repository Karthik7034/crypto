import NextAuth from "next-auth";
import CredentialsProvider from "next-auth/providers/credentials";
import { PrismaAdapter } from "@auth/prisma-adapter";
import prisma from "@/lib/prisma";
import bcrypt from "bcryptjs";

const handler = NextAuth({
    adapter: PrismaAdapter(prisma) as ReturnType<typeof PrismaAdapter>,
    providers: [
        CredentialsProvider({
            name: "credentials",
            credentials: {
                email: { label: "Email", type: "email" },
                password: { label: "Password", type: "password" },
            },
            async authorize(credentials) {
                if (!credentials?.email || !credentials?.password) return null;
                const user = await prisma.user.findUnique({
                    where: { email: credentials.email as string },
                });
                if (!user || !user.password) return null;
                const isValid = await bcrypt.compare(credentials.password as string, user.password);
                if (!isValid) return null;
                return { id: user.id, name: user.name, email: user.email, image: user.image };
            },
        }),
    ],
    session: { strategy: "jwt" },
    pages: { signIn: "/auth/login", newUser: "/dashboard" },
    callbacks: {
        async jwt({ token, user }) {
            if (user) token.id = user.id;
            return token;
        },
        async session({ session, token }) {
            if (session.user) (session.user as { id?: string }).id = token.id as string;
            return session;
        },
    },
});

export { handler as GET, handler as POST };
