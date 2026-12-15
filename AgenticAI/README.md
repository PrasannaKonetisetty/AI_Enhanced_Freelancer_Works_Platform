# Agentic AI module

The `FreelancerProjectMatchingAgent` is implemented as a deterministic, inspectable multi-step workflow using backend API tools and live PostgreSQL records.

## Freelancer workflow
1. Understand the freelancer's request.
2. Retrieve the signed-in freelancer profile.
3. Retrieve open project listings.
4. Compare required skills against saved skills; calculate experience, availability and portfolio evidence signals.
5. Rank projects and explain matched skills and gaps.
6. Retrieve the selected project and prepare a contextual proposal draft.
7. Present the draft for review and editing.
8. Submit only after the freelancer explicitly approves.

## Client workflow
1. Verify the signed-in client owns the requested project.
2. Retrieve active freelancer profiles and portfolio records.
3. Compare project requirements with each profile.
4. Rank candidates and explain matches and gaps.
5. Leave all application review and hiring decisions to the client.

## Safety controls
- No fabricated profile facts are used in matching or proposal context.
- Role-based authorization protects routes.
- A client can request candidate recommendations only for their own project.
- The application submission endpoint requires `approved: true`.
- Duplicate applications are rejected.
- Recommendation scores are heuristic indicators and must not be treated as hiring decisions.
