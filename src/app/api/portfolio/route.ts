import { NextRequest, NextResponse } from "next/server";
import prisma from "@/lib/prisma";

// GET all positions for a user
export async function GET(req: NextRequest) {
    const userId = req.headers.get("x-user-id") || "default-user";

    try {
        const positions = await prisma.position.findMany({
            where: { userId, status: "open" },
            orderBy: { openedAt: "desc" },
        });

        // Calculate portfolio summary
        const totalValue = positions.reduce((sum, p) => sum + p.entryPrice * p.amount, 0);
        const totalPnl = positions.reduce((sum, p) => sum + p.pnl, 0);

        return NextResponse.json({
            positions,
            summary: {
                totalValue,
                totalPnl,
                totalPnlPct: totalValue > 0 ? (totalPnl / totalValue) * 100 : 0,
                positionCount: positions.length,
            },
        });
    } catch (error) {
        console.error("Portfolio GET error:", error);
        return NextResponse.json({ positions: [], summary: { totalValue: 0, totalPnl: 0, totalPnlPct: 0, positionCount: 0 } });
    }
}

// POST: Create a new position
export async function POST(req: NextRequest) {
    try {
        const body = await req.json();
        const userId = req.headers.get("x-user-id") || "default-user";

        const position = await prisma.position.create({
            data: {
                userId,
                symbol: body.symbol,
                side: body.side,
                entryPrice: body.entryPrice,
                amount: body.amount,
                leverage: body.leverage || 1,
                stopLoss: body.stopLoss,
                takeProfit: body.takeProfit,
            },
        });

        return NextResponse.json(position, { status: 201 });
    } catch (error) {
        console.error("Position create error:", error);
        return NextResponse.json({ error: "Failed to create position" }, { status: 500 });
    }
}
