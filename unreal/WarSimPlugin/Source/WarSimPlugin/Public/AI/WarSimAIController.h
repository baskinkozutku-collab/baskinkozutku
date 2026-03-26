#pragma once

#include "CoreMinimal.h"
#include "AIController.h"
#include "BehaviorTree/BehaviorTree.h"
#include "BehaviorTree/BlackboardComponent.h"
#include "Perception/AIPerceptionComponent.h"
#include "Perception/AISenseConfig_Sight.h"
#include "Perception/AISenseConfig_Hearing.h"
#include "WarSimAIController.generated.h"

/**
 * Savaş simülasyonu düşman AI controller'ı.
 * Behavior Tree + AI Perception + Blackboard kullanır.
 *
 * Blackboard anahtarları:
 *   TargetActor     (Object) - Saldırı hedefi
 *   HomeLocation    (Vector) - Başlangıç konumu
 *   PatrolTarget    (Vector) - Devriye hedefi
 *   bShouldFlee     (Bool)   - Geri çekilme bayrağı
 *   TacticalPhase   (Int)    - 0:Hold, 1:Advance, 2:Flank, 3:Attack
 *   AllyCount       (Int)    - Yakındaki dost birim sayısı
 */
UENUM(BlueprintType)
enum class ETacticalPhase : uint8
{
    Hold    UMETA(DisplayName = "Pozisyon Tut"),
    Advance UMETA(DisplayName = "İlerle"),
    Flank   UMETA(DisplayName = "Flanklama"),
    Attack  UMETA(DisplayName = "Saldır"),
    Retreat UMETA(DisplayName = "Geri Çekil"),
};

UENUM(BlueprintType)
enum class EAIDifficulty : uint8
{
    Easy   UMETA(DisplayName = "Kolay"),
    Normal UMETA(DisplayName = "Normal"),
    Hard   UMETA(DisplayName = "Zor"),
    Expert UMETA(DisplayName = "Uzman"),
};

UCLASS()
class WARSIMPLUGIN_API AWarSimAIController : public AAIController
{
    GENERATED_BODY()

public:
    AWarSimAIController();

    virtual void OnPossess(APawn* InPawn) override;
    virtual void OnUnPossess() override;
    virtual void Tick(float DeltaTime) override;

    /** Behavior Tree'yi başlatır */
    UFUNCTION(BlueprintCallable, Category="WarSim|AI")
    void StartBehaviorTree();

    /** Hedefe ateş açar */
    UFUNCTION(BlueprintCallable, Category="WarSim|AI")
    void FireAtTarget(AActor* Target);

    /** En yakın düşmanı bulur */
    UFUNCTION(BlueprintCallable, Category="WarSim|AI")
    AActor* FindNearestEnemy(float Radius = 2000.f);

    /** Flanklama pozisyonu hesaplar */
    UFUNCTION(BlueprintCallable, Category="WarSim|AI")
    FVector CalculateFlankPosition(AActor* Target);

    /** Koordineli saldırı - yakın dostu uyarır */
    UFUNCTION(BlueprintCallable, Category="WarSim|AI")
    void CoordinateAttackWithAllies(AActor* Target, float CoordRadius = 1500.f);

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="WarSim|AI")
    UBehaviorTree* BehaviorTree;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="WarSim|AI")
    EAIDifficulty Difficulty = EAIDifficulty::Normal;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="WarSim|AI")
    float SightRadius = 2000.f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="WarSim|AI")
    float RetreatHealthThreshold = 0.35f;

    UPROPERTY(EditAnywhere, BlueprintReadWrite, Category="WarSim|AI")
    float FlankingProbability = 0.35f;

protected:
    UPROPERTY()
    UAIPerceptionComponent* PerceptionComp;

    UPROPERTY()
    UBlackboardComponent* BlackboardComp;

    UFUNCTION()
    void OnTargetPerceived(AActor* Actor, FAIStimulus Stimulus);

    void UpdateBlackboard();
    void UpdateTacticalPhase();
    float GetCurrentHealthRatio() const;
    int32 CountNearbyAllies(float Radius) const;

    FTimerHandle TacticalUpdateTimer;
    ETacticalPhase CurrentPhase = ETacticalPhase::Hold;

    /** Expert modunda MCTS taktik planlama */
    ETacticalPhase RunMCTSTactics();
    float EvaluateGameState() const;
};
