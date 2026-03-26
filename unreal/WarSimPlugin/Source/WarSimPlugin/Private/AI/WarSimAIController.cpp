#include "AI/WarSimAIController.h"
#include "BehaviorTree/BehaviorTreeComponent.h"
#include "BehaviorTree/BlackboardComponent.h"
#include "Perception/AISenseConfig_Sight.h"
#include "Perception/AISenseConfig_Hearing.h"
#include "Perception/AIPerceptionComponent.h"
#include "NavigationSystem.h"
#include "GameFramework/Pawn.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "DrawDebugHelpers.h"
#include "TimerManager.h"

// Blackboard anahtar isimleri
static const FName BB_TargetActor    = TEXT("TargetActor");
static const FName BB_HomeLocation   = TEXT("HomeLocation");
static const FName BB_PatrolTarget   = TEXT("PatrolTarget");
static const FName BB_ShouldFlee     = TEXT("bShouldFlee");
static const FName BB_TacticalPhase  = TEXT("TacticalPhase");
static const FName BB_AllyCount      = TEXT("AllyCount");

AWarSimAIController::AWarSimAIController()
{
    PrimaryActorTick.bCanEverTick = true;

    // AI Perception
    PerceptionComp = CreateDefaultSubobject<UAIPerceptionComponent>(TEXT("PerceptionComp"));
    SetPerceptionComponent(*PerceptionComp);

    // Sight
    UAISenseConfig_Sight* SightConfig = CreateDefaultSubobject<UAISenseConfig_Sight>(TEXT("SightConfig"));
    SightConfig->SightRadius          = SightRadius;
    SightConfig->LoseSightRadius      = SightRadius * 1.25f;
    SightConfig->PeripheralVisionAngleDegrees = 90.f;
    SightConfig->DetectionByAffiliation.bDetectEnemies   = true;
    SightConfig->DetectionByAffiliation.bDetectFriendlies = false;
    SightConfig->DetectionByAffiliation.bDetectNeutrals  = false;
    PerceptionComp->ConfigureSense(*SightConfig);

    // Hearing
    UAISenseConfig_Hearing* HearingConfig = CreateDefaultSubobject<UAISenseConfig_Hearing>(TEXT("HearingConfig"));
    HearingConfig->HearingRange = 1500.f;
    HearingConfig->DetectionByAffiliation.bDetectEnemies = true;
    PerceptionComp->ConfigureSense(*HearingConfig);

    PerceptionComp->SetDominantSense(UAISense_Sight::StaticClass());
    PerceptionComp->OnTargetPerceptionUpdated.AddDynamic(this, &AWarSimAIController::OnTargetPerceived);
}

void AWarSimAIController::OnPossess(APawn* InPawn)
{
    Super::OnPossess(InPawn);

    // Başlangıç konumunu kaydet
    if (InPawn)
    {
        FVector HomePos = InPawn->GetActorLocation();
        GetBlackboardComponent()->SetValueAsVector(BB_HomeLocation, HomePos);
    }

    StartBehaviorTree();

    // Taktik güncelleme - 0.5 saniyede bir
    float UpdateInterval = 0.5f;
    switch (Difficulty)
    {
        case EAIDifficulty::Expert: UpdateInterval = 0.1f; break;
        case EAIDifficulty::Hard:   UpdateInterval = 0.25f; break;
        case EAIDifficulty::Easy:   UpdateInterval = 1.0f; break;
        default: break;
    }

    GetWorldTimerManager().SetTimer(
        TacticalUpdateTimer,
        this,
        &AWarSimAIController::UpdateTacticalPhase,
        UpdateInterval,
        true
    );
}

void AWarSimAIController::OnUnPossess()
{
    Super::OnUnPossess();
    GetWorldTimerManager().ClearTimer(TacticalUpdateTimer);
    StopLogic("Pawn removed");
}

void AWarSimAIController::Tick(float DeltaTime)
{
    Super::Tick(DeltaTime);
    UpdateBlackboard();
}

void AWarSimAIController::StartBehaviorTree()
{
    if (BehaviorTree)
    {
        RunBehaviorTree(BehaviorTree);
    }
}

void AWarSimAIController::OnTargetPerceived(AActor* Actor, FAIStimulus Stimulus)
{
    if (Stimulus.WasSuccessfullySensed())
    {
        // Hedefe saldır
        GetBlackboardComponent()->SetValueAsObject(BB_TargetActor, Actor);
        CurrentPhase = ETacticalPhase::Attack;
        GetBlackboardComponent()->SetValueAsInt(BB_TacticalPhase, (int32)CurrentPhase);

        // Koordineli saldırı (Hard/Expert)
        if (Difficulty >= EAIDifficulty::Hard)
        {
            CoordinateAttackWithAllies(Actor, 2000.f);
        }
    }
    else
    {
        // Hedef görüş dışına çıktı
        GetBlackboardComponent()->ClearValue(BB_TargetActor);
    }
}

AActor* AWarSimAIController::FindNearestEnemy(float Radius)
{
    APawn* MyPawn = GetPawn();
    if (!MyPawn) return nullptr;

    TArray<AActor*> AllPawns;
    UGameplayStatics::GetAllActorsOfClass(GetWorld(), APawn::StaticClass(), AllPawns);

    AActor* Nearest = nullptr;
    float NearestDist = FLT_MAX;

    for (AActor* Other : AllPawns)
    {
        if (Other == MyPawn) continue;

        // Takım kontrolü (tag bazlı)
        if (!Other->ActorHasTag(TEXT("Team_Blue"))) continue;

        float Dist = FVector::Dist(MyPawn->GetActorLocation(), Other->GetActorLocation());
        if (Dist < Radius && Dist < NearestDist)
        {
            NearestDist = Dist;
            Nearest = Other;
        }
    }
    return Nearest;
}

FVector AWarSimAIController::CalculateFlankPosition(AActor* Target)
{
    if (!Target || !GetPawn()) return FVector::ZeroVector;

    FVector TargetLoc  = Target->GetActorLocation();
    FVector MyLoc      = GetPawn()->GetActorLocation();
    FVector ToTarget   = (TargetLoc - MyLoc).GetSafeNormal();

    // 90 derece sağa veya sola flank
    FVector Right = FVector::CrossProduct(ToTarget, FVector::UpVector);
    bool bFlankRight = (FMath::RandBool());
    FVector FlankDir = bFlankRight ? Right : -Right;

    // 1500cm (15m) uzaklıkta flank noktası
    FVector FlankPos = TargetLoc + FlankDir * 1500.f;

    // NavMesh üzerinde en yakın geçerli nokta
    FNavLocation NavLoc;
    UNavigationSystemV1* NavSys = UNavigationSystemV1::GetCurrent(GetWorld());
    if (NavSys && NavSys->ProjectPointToNavigation(FlankPos, NavLoc, FVector(500.f, 500.f, 300.f)))
    {
        return NavLoc.Location;
    }
    return FlankPos;
}

void AWarSimAIController::CoordinateAttackWithAllies(AActor* Target, float CoordRadius)
{
    if (!GetPawn()) return;

    TArray<AActor*> Allies;
    UGameplayStatics::GetAllActorsWithTag(GetWorld(), TEXT("Team_Red"), Allies);

    for (AActor* Ally : Allies)
    {
        if (Ally == GetPawn()) continue;
        float Dist = FVector::Dist(GetPawn()->GetActorLocation(), Ally->GetActorLocation());
        if (Dist > CoordRadius) continue;

        AWarSimAIController* AllyCtrl = Cast<AWarSimAIController>(
            Cast<APawn>(Ally)->GetController()
        );
        if (AllyCtrl && AllyCtrl->GetBlackboardComponent())
        {
            // Müttefike hedefi bildir
            AllyCtrl->GetBlackboardComponent()->SetValueAsObject(BB_TargetActor, Target);
        }
    }
}

void AWarSimAIController::UpdateBlackboard()
{
    if (!GetBlackboardComponent()) return;

    // Müttefik sayısını güncelle
    int32 AllyCount = CountNearbyAllies(2000.f);
    GetBlackboardComponent()->SetValueAsInt(BB_AllyCount, AllyCount);

    // Geri çekilme kontrolü
    float HPRatio = GetCurrentHealthRatio();
    bool bShouldFlee = (HPRatio < RetreatHealthThreshold);
    GetBlackboardComponent()->SetValueAsBool(BB_ShouldFlee, bShouldFlee);
}

void AWarSimAIController::UpdateTacticalPhase()
{
    ETacticalPhase NewPhase;

    if (Difficulty == EAIDifficulty::Expert)
    {
        NewPhase = RunMCTSTactics();
    }
    else
    {
        // Basit kural tabanlı taktik
        float HP = GetCurrentHealthRatio();
        bool bHasTarget = (GetBlackboardComponent()->GetValueAsObject(BB_TargetActor) != nullptr);
        int32 Allies = CountNearbyAllies(2000.f);

        if (HP < RetreatHealthThreshold)
        {
            NewPhase = ETacticalPhase::Retreat;
        }
        else if (bHasTarget)
        {
            // Hard moddaysa flank ihtimali ekle
            if (Difficulty >= EAIDifficulty::Hard && FMath::FRand() < FlankingProbability)
                NewPhase = ETacticalPhase::Flank;
            else
                NewPhase = ETacticalPhase::Attack;
        }
        else if (Allies < 2)
        {
            // Tek başınaysa pozisyon tut
            NewPhase = ETacticalPhase::Hold;
        }
        else
        {
            NewPhase = ETacticalPhase::Advance;
        }
    }

    if (NewPhase != CurrentPhase)
    {
        CurrentPhase = NewPhase;
        GetBlackboardComponent()->SetValueAsInt(BB_TacticalPhase, (int32)CurrentPhase);
    }
}

ETacticalPhase AWarSimAIController::RunMCTSTactics()
{
    /**
     * Simplified MCTS (Monte Carlo Tree Search) taktik planlama.
     * Her olası hareket için N simülasyon yaparak en yüksek skoru seçer.
     */
    const int32 SIMULATIONS = 20;
    const TArray<ETacticalPhase> Options = {
        ETacticalPhase::Hold,
        ETacticalPhase::Advance,
        ETacticalPhase::Flank,
        ETacticalPhase::Attack,
        ETacticalPhase::Retreat,
    };

    float BestScore = -FLT_MAX;
    ETacticalPhase BestPhase = ETacticalPhase::Hold;

    for (ETacticalPhase Option : Options)
    {
        float TotalScore = 0.f;
        for (int32 i = 0; i < SIMULATIONS; i++)
        {
            // Mevcut durumu simüle et + rastgele noise ekle
            float BaseScore = EvaluateGameState();
            float Noise = FMath::FRandRange(-0.1f, 0.1f);

            // Her taktik için bonus/ceza
            switch (Option)
            {
                case ETacticalPhase::Attack:
                    BaseScore += (GetCurrentHealthRatio() > 0.6f) ? 0.3f : -0.2f;
                    break;
                case ETacticalPhase::Flank:
                    BaseScore += 0.2f; // Flank her zaman faydalı
                    break;
                case ETacticalPhase::Retreat:
                    BaseScore += (GetCurrentHealthRatio() < 0.35f) ? 0.4f : -0.3f;
                    break;
                case ETacticalPhase::Advance:
                    BaseScore += (CountNearbyAllies(2000.f) >= 2) ? 0.25f : 0.0f;
                    break;
                default:
                    break;
            }
            TotalScore += BaseScore + Noise;
        }

        float AvgScore = TotalScore / SIMULATIONS;
        if (AvgScore > BestScore)
        {
            BestScore = AvgScore;
            BestPhase = Option;
        }
    }

    return BestPhase;
}

float AWarSimAIController::EvaluateGameState() const
{
    // Basit skor: HP oranı + müttefik sayısı - düşman yakınlığı
    float Score = GetCurrentHealthRatio();
    Score += CountNearbyAllies(2000.f) * 0.1f;

    // Düşman yakınsa skor düşsün (tehlike)
    const_cast<AWarSimAIController*>(this)->FindNearestEnemy(1000.f)
        ? Score -= 0.2f : Score += 0.1f;

    return FMath::Clamp(Score, 0.f, 1.f);
}

float AWarSimAIController::GetCurrentHealthRatio() const
{
    // Pawn'ın health component'ından okunur
    // Blueprint'te override edilmeli
    return 1.0f;
}

int32 AWarSimAIController::CountNearbyAllies(float Radius) const
{
    if (!GetPawn()) return 0;

    TArray<AActor*> Allies;
    UGameplayStatics::GetAllActorsWithTag(GetWorld(), TEXT("Team_Red"), Allies);

    int32 Count = 0;
    for (AActor* Ally : Allies)
    {
        if (Ally == GetPawn()) continue;
        if (FVector::Dist(GetPawn()->GetActorLocation(), Ally->GetActorLocation()) < Radius)
            Count++;
    }
    return Count;
}
