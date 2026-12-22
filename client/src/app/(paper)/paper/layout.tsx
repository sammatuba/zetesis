import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "../../globals.css";
import { AppSidebar } from "@/components/sidebar/AppSidebar";
import { SidebarInset, SidebarProvider, SidebarTrigger } from "@/components/ui/sidebar";
import { Separator } from "@/components/ui/separator";
import { AuthProvider } from "@/lib/auth";

import { Toaster } from "@/components/ui/sonner";
import { PostHogProvider, ThemeProvider } from "@/lib/providers";
import { SharePaperButton } from '@/components/SharePaperButton';

import { SidebarController } from "@/components/utils/SidebarAutoCollapse";
import { PageTitle } from "@/components/utils/PageTitle";
import Image from "next/image";
import Link from "next/link";
import { ManageProjectsButton } from "@/components/ManageProjectsButton";
import { MobilePaperMenu } from "@/components/MobilePaperMenu";
import { CitePaperButton } from "@/components/CitePaperButton";
const geistSans = Geist({
	variable: "--font-geist-sans",
	subsets: ["latin"],
});

const geistMono = Geist_Mono({
	variable: "--font-geist-mono",
	subsets: ["latin"],
});

export const metadata: Metadata = {
	description: "Read research papers, record findings, and tie each claim to its evidence.",
	icons: {
		icon: "/icon.svg"
	},
	openGraph: {
		title: "Zetesis",
		description: "Read research papers, record findings, and tie each claim to its evidence.",
		type: "website",
	},
	twitter: {
		card: "summary",
		title: "Zetesis",
		description: "Read research papers, record findings, and tie each claim to its evidence.",
	},
};

export default function RootLayout({
	children,
}: Readonly<{
	children: React.ReactNode;
}>) {
	return (
		<html lang="en" suppressHydrationWarning>
			<head>
				<script
					id="theme-script"
					dangerouslySetInnerHTML={{
						__html: `
      try {
        if (localStorage.getItem('darkMode') === 'dark' ||
            (!localStorage.getItem('darkMode') && window.matchMedia('(prefers-color-scheme: dark)').matches)) {
          document.documentElement.classList.add('dark');
        } else {
          document.documentElement.classList.remove('dark');
        }
      } catch (e) {}
    `,
					}}
				/>
			</head>
			<body
				className={`${geistSans.variable} ${geistMono.variable} antialiased`}
			>
				<ThemeProvider>
					<AuthProvider>
						<PostHogProvider>
							<PageTitle />
							<SidebarProvider>
								<AppSidebar />
								<SidebarInset>
									<header className="flex h-12 shrink-0 items-center gap-2 border-b px-4">
										<SidebarTrigger className="-ml-1" />
										<Separator orientation="vertical" className="mr-2 h-4" />
										<Link href="/" className="flex flex-1 items-center gap-2 hover:opacity-80 transition-opacity">
											<Image
												src="/zetesis.svg"
												width={24}
												height={24}
												alt="Zetesis Logo"
											/>
											<span className="text-sm font-semibold">Zetesis</span>
										</Link>
									{/* Desktop buttons */}
								<div className="hidden md:flex items-center gap-2">
									<ManageProjectsButton />
									<CitePaperButton />
									<SharePaperButton />
								</div>
									{/* Mobile menu */}
									<MobilePaperMenu />
									</header>
									<SidebarController>
										{children}
									</SidebarController>
								</SidebarInset>
							</SidebarProvider>
						</PostHogProvider>
					</AuthProvider>
				</ThemeProvider>
				<Toaster
					position="top-right"
					richColors
					duration={3000}
				/>
			</body>
		</html>
	);
}
