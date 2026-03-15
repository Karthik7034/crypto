import { NextRequest, NextResponse } from "next/server";
import prisma from "@/lib/prisma";

export async function GET(req: NextRequest) {
    const userId = req.headers.get("x-user-id") || "default-user";
    try {
        const bots = await prisma.bot.findMany({
            where: { userId },
            orderBy: { createdAt: "desc" },
        });
        return NextResponse.json({ bots });
    } catch {
        return NextResponse.json({ bots: [] });
    }
}

export async function POST(req: NextRequest) {
    try {
        const body = await req.json();
        const userId = req.headers.get("x-user-id") || "default-user";

        const bot = await prisma.bot.create({
            data: {
                userId,
                name: body.name,
                strategy: body.strategy,
                pair: body.pair,
                exchange: body.exchange || "binance",
                config: JSON.stringify(body.config || {}),
                invested: body.invested || 0,
                status: "running",
            },
        });
        return NextResponse.json(bot, { status: 201 });
    } catch (error) {
        console.error("Bot create error:", error);
        return NextResponse.json({ error: "Failed to create bot" }, { status: 500 });
    }
}

export async function PATCH(req: NextRequest) {
    try {
        const { id, status } = await req.json();
        const bot = await prisma.bot.update({
            where: { id },
            data: { status },
        });
        return NextResponse.json(bot);
    } catch (error) {
        console.error("Bot update error:", error);
        return NextResponse.json({ error: "Failed to update bot" }, { status: 500 });
    }
}
