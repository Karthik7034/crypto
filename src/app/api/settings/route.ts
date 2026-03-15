import { NextRequest, NextResponse } from "next/server";
import prisma from "@/lib/prisma";

export async function GET(req: NextRequest) {
    const userId = req.headers.get("x-user-id") || "default-user";
    try {
        let settings = await prisma.settings.findUnique({ where: { userId } });
        if (!settings) {
            settings = await prisma.settings.create({ data: { userId } });
        }
        return NextResponse.json(settings);
    } catch {
        return NextResponse.json({});
    }
}

export async function PUT(req: NextRequest) {
    try {
        const body = await req.json();
        const userId = req.headers.get("x-user-id") || "default-user";
        const settings = await prisma.settings.upsert({
            where: { userId },
            update: body,
            create: { userId, ...body },
        });
        return NextResponse.json(settings);
    } catch (error) {
        console.error("Settings update error:", error);
        return NextResponse.json({ error: "Failed to update settings" }, { status: 500 });
    }
}
