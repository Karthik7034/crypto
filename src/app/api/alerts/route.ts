import { NextRequest, NextResponse } from "next/server";
import prisma from "@/lib/prisma";

export async function GET(req: NextRequest) {
    const userId = req.headers.get("x-user-id") || "default-user";
    try {
        const alerts = await prisma.alert.findMany({
            where: { userId },
            orderBy: { createdAt: "desc" },
        });
        return NextResponse.json({ alerts });
    } catch {
        return NextResponse.json({ alerts: [] });
    }
}

export async function POST(req: NextRequest) {
    try {
        const body = await req.json();
        const userId = req.headers.get("x-user-id") || "default-user";
        const alert = await prisma.alert.create({
            data: {
                userId,
                symbol: body.symbol,
                condition: body.condition,
                price: body.price,
            },
        });
        return NextResponse.json(alert, { status: 201 });
    } catch (error) {
        console.error("Alert create error:", error);
        return NextResponse.json({ error: "Failed to create alert" }, { status: 500 });
    }
}

export async function DELETE(req: NextRequest) {
    try {
        const { id } = await req.json();
        await prisma.alert.delete({ where: { id } });
        return NextResponse.json({ success: true });
    } catch (error) {
        console.error("Alert delete error:", error);
        return NextResponse.json({ error: "Failed to delete alert" }, { status: 500 });
    }
}
