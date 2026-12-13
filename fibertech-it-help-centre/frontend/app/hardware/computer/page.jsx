import IssueBrowser from "../../../components/IssueBrowser";

export default function SubcategoryPage() {
    return (
        <IssueBrowser
            categorySlug="hardware"
            subcategorySlug="computer-desktop"
            routeSubcategorySlug="computer"
            backLabel="Back to Hardware"
        />
    );
}