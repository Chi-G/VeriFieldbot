"""
CleanOps — Job Checklists
===========================
Defines the step-by-step checklist for each YLCS service type.
Add or edit checklists here as YLCS adds new service offerings.
"""

CHECKLISTS: dict[str, list[str]] = {
    "deep_clean": [
        "Dust and wipe all surfaces (tables, shelves, windowsills)",
        "Clean all glass surfaces and mirrors",
        "Scrub bathrooms — toilet, sink, tiles, and floor",
        "Mop all hard floors with disinfectant",
        "Vacuum all carpets and rugs",
        "Clean kitchen — surfaces, sink, inside microwave",
        "Empty and wipe all bins",
        "Wipe down all light switches and door handles",
        "Take before and after photos of each room",
    ],
    "fumigation": [
        "Confirm client has vacated the premises",
        "Seal all food, water sources, and pet items",
        "Apply fumigant to all target zones per safety protocol",
        "Treat roof spaces, wall cavities, and drainage points",
        "Seal premises for the required exposure period",
        "Ventilate premises after exposure time",
        "Conduct post-treatment inspection",
        "Brief client on re-entry safety instructions",
        "Take before and after photos",
    ],
    "post_construction": [
        "Remove all construction debris and dust",
        "Clean all windows (inside and outside if accessible)",
        "Scrub tiles and grout of cement and paint residue",
        "Clean all fixtures — sinks, toilets, taps, door handles",
        "Wipe down all surfaces — walls, skirting boards, cabinets",
        "Polish floors or scrub as appropriate",
        "Remove protective plastic/film from surfaces",
        "Final sweep and mop of all rooms",
        "Take before and after photos",
    ],
    "carpet_cleaning": [
        "Inspect carpet for stains and note their locations",
        "Pre-treat all visible stains with appropriate solution",
        "Vacuum entire carpet thoroughly",
        "Apply cleaning solution and agitate with brush",
        "Extract moisture with wet vacuum or machine",
        "Rinse and extract again",
        "Allow to air-dry or use drying fan",
        "Final inspection — check all stains are treated",
        "Take before and after photos",
    ],
    "janitorial": [
        "Empty and replace bin liners in all areas",
        "Clean and disinfect all restrooms",
        "Replenish soap, paper towels, and toilet rolls",
        "Sweep and mop all common areas",
        "Wipe down reception, lobby surfaces, and glass doors",
        "Clean kitchen/break room surfaces and sink",
        "Vacuum carpeted areas",
        "Report any maintenance issues noticed",
    ],
}

SERVICE_LABELS: dict[str, str] = {
    "deep_clean":          "Deep Clean",
    "fumigation":          "Fumigation",
    "post_construction":   "Post-Construction Clean",
    "carpet_cleaning":     "Carpet Cleaning",
    "janitorial":          "Janitorial Service",
}


def get_checklist(service_type: str) -> list[str] | None:
    """Return the checklist for a given service type key."""
    return CHECKLISTS.get(service_type)


def format_checklist_message(service_type: str) -> str:
    """Format a checklist as a numbered WhatsApp message."""
    label     = SERVICE_LABELS.get(service_type, service_type.replace("_", " ").title())
    tasks     = CHECKLISTS.get(service_type, [])
    task_text = "\n".join(f"{i+1}. {task}" for i, task in enumerate(tasks))
    return (
        f"*{label} Checklist*\n\n"
        f"{task_text}\n\n"
        f"Reply *DONE* when you have completed all tasks and submitted your photos."
    )
