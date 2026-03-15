import { NextResponse } from 'next/server';

export async function GET() {
    try {
        const res = await fetch('http://localhost:5000/api/news-intelligence', {
            next: { revalidate: 300 }, // Cache 5 min
        });
        if (!res.ok) throw new Error(`AI server: ${res.status}`);
        const data = await res.json();
        return NextResponse.json(data);
    } catch {
        return NextResponse.json({ success: false, error: 'News intelligence unavailable' }, { status: 503 });
    }
}
