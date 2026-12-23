---
name: shadcn-ui
description: Component library guidance for shadcn/ui — accessible, composable React components built on Radix UI primitives with Tailwind CSS. Use when building dashboards, forms, dialogs, navigation, data tables, or any UI components in a Next.js/React project that uses Tailwind. Covers installation, CLI usage, component variants, Tailwind v4 compatibility, and when to extend vs. use as-is.
license: MIT
---

# shadcn/ui

## What It Is

shadcn/ui is **not a component library you install as a package**. It is a collection of re-usable components that you copy into your project and own. The `npx shadcn@latest add <component>` command copies source code into your `components/ui/` directory — you modify it directly. There is no runtime dependency on a `shadcn` package.

Built on: **Radix UI** (headless, accessible primitives) + **Tailwind CSS** (styling) + **class-variance-authority** (variant management) + **clsx/tailwind-merge** (class merging).

## Installation (new project)

```bash
npx shadcn@latest init
```

Follow prompts: TypeScript, style (Default or New York), base color, CSS variables, Tailwind config path, components alias (`@/components`), utils alias (`@/lib/utils`).

### Tailwind v4 note

Tailwind v4 is supported from shadcn CLI v2.3+. With v4, CSS variables are defined in your global CSS with `@theme {}` blocks rather than `tailwind.config.js`. When the project uses Tailwind v4 (for example through `@tailwindcss/postcss`), run:

```bash
npx shadcn@latest init
```

The CLI detects v4 automatically. Do **not** manually edit `tailwind.config.js` — v4 has no config file by default.

## Adding Components

```bash
# Add individual components
npx shadcn@latest add button
npx shadcn@latest add card dialog input label
npx shadcn@latest add table data-table

# Add multiple at once
npx shadcn@latest add button card input dialog
```

Components land in `components/ui/<component>.tsx`. Import them from `@/components/ui/<component>`.

## Core Components Reference

### Button
```tsx
import { Button } from "@/components/ui/button"

// Variants: default | destructive | outline | secondary | ghost | link
// Sizes: default | sm | lg | icon
<Button variant="default" size="lg">Request a demo</Button>
<Button variant="outline">Learn more</Button>
<Button variant="ghost" size="icon"><ChevronRight /></Button>
```

### Card
```tsx
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"

<Card>
  <CardHeader>
    <CardTitle>Heading</CardTitle>
    <CardDescription>Sub text</CardDescription>
  </CardHeader>
  <CardContent>Content</CardContent>
  <CardFooter>Footer</CardFooter>
</Card>
```

### Dialog / Modal
```tsx
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog"

<Dialog>
  <DialogTrigger asChild>
    <Button>Open</Button>
  </DialogTrigger>
  <DialogContent>
    <DialogHeader>
      <DialogTitle>Title</DialogTitle>
    </DialogHeader>
    {/* content */}
  </DialogContent>
</Dialog>
```

### Form + Input (React Hook Form integration)
```bash
npx shadcn@latest add form input label
```
```tsx
import { Form, FormControl, FormField, FormItem, FormLabel, FormMessage } from "@/components/ui/form"
import { Input } from "@/components/ui/input"
import { useForm } from "react-hook-form"
import { zodResolver } from "@hookform/resolvers/zod"
import * as z from "zod"

const schema = z.object({ email: z.string().email() })
const form = useForm({ resolver: zodResolver(schema) })

<Form {...form}>
  <form onSubmit={form.handleSubmit(onSubmit)}>
    <FormField control={form.control} name="email" render={({ field }) => (
      <FormItem>
        <FormLabel>Email</FormLabel>
        <FormControl><Input placeholder="you@company.com" {...field} /></FormControl>
        <FormMessage />
      </FormItem>
    )} />
  </form>
</Form>
```

### Data Table
```bash
npx shadcn@latest add table
```
Uses TanStack Table (v8). Follow the [shadcn data table guide](https://ui.shadcn.com/docs/components/data-table) — define columns with `ColumnDef[]`, pass to `useReactTable()`, render with `<Table>` primitives.

### Navigation Menu
```bash
npx shadcn@latest add navigation-menu
```

### Sheet (Slide-over panel)
```bash
npx shadcn@latest add sheet
```
```tsx
<Sheet>
  <SheetTrigger asChild><Button>Open menu</Button></SheetTrigger>
  <SheetContent side="right">...</SheetContent>
</Sheet>
```

## Theming and CSS Variables

shadcn uses CSS custom properties for theming. These live in `globals.css`:

```css
:root {
  --background: 0 0% 100%;
  --foreground: 222.2 84.4% 4.9%;
  --primary: 222.2 47.4% 11.2%;
  --primary-foreground: 210 40% 98%;
  /* ... etc */
}
.dark { /* dark mode overrides */ }
```

**Integration with your brand tokens:** When the project has its own design tokens (like `--brand-danger`, `--brand-primary`, `--brand-accent`), map them to shadcn's semantic variables in globals.css:
```css
:root {
  --primary: /* map to brand-primary HSL */;
  --destructive: /* map to brand-danger HSL */;
  --ring: /* map to brand-accent HSL */;
}
```

## cn() utility

shadcn expects a `cn()` helper for merging classes. It lives in `lib/utils.ts`:

```ts
import { type ClassValue, clsx } from "clsx"
import { twMerge } from "tailwind-merge"

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}
```

Always use `cn()` when combining Tailwind classes conditionally — it handles conflicts correctly (e.g. `cn("p-4", conditional && "p-8")` → `p-8`).

## Extending Components

Since components live in your codebase, extend by:
1. Editing `components/ui/<component>.tsx` directly for global changes
2. Creating a wrapper component that takes custom props and passes to the base

```tsx
// components/ui/button-brand.tsx — extends Button with brand defaults
import { Button, ButtonProps } from "@/components/ui/button"
import { cn } from "@/lib/utils"

export function BrandButton({ className, ...props }: ButtonProps) {
  return <Button className={cn("rounded-full font-bold", className)} {...props} />
}
```

## Accessibility Guarantees

Every shadcn component built on Radix UI provides:
- ✅ Keyboard navigation (Tab, Enter, Space, Arrow keys, Escape)
- ✅ ARIA roles, states, and properties
- ✅ Focus management (trap in dialogs, restore on close)
- ✅ Screen reader announcements

Do NOT override `role`, `aria-*`, or `tabIndex` unless you know exactly why.

## When to Use shadcn vs. raw HTML

Use shadcn components for:
- Interactive elements: buttons, inputs, selects, checkboxes, switches
- Overlay patterns: dialogs, sheets, popovers, tooltips, dropdowns
- Data display: tables, cards, badges, avatars
- Navigation: menus, tabs, breadcrumbs

Use raw HTML + Tailwind for:
- Static layout containers (sections, grids, dividers)
- One-off decorative elements with no interaction
- Cases where the component overhead is genuinely unnecessary

## Do Not

- ❌ `npm install shadcn-ui` — that's an old, unofficial package. Use `npx shadcn@latest`
- ❌ Modify `node_modules` shadcn files — components are in your project, not node_modules
- ❌ Skip `cn()` — raw string concatenation breaks with Tailwind class conflicts
- ❌ Nest `<Dialog>` inside another `<Dialog>` without setting `modal={false}` on the inner one
- ❌ Forget `asChild` on `<DialogTrigger>` when wrapping a custom element (causes double DOM node)
