import { Suspense } from "react";
import { Workspace } from "@/components/Workspace";

export default function RepoPage({ params }: PageProps<"/[owner]/[name]">) {
  return (
    <Suspense>
      {params.then(({ owner, name }) => (
        <Workspace key={`${owner}/${name}`} repo={`${owner}/${name}`} />
      ))}
    </Suspense>
  );
}
