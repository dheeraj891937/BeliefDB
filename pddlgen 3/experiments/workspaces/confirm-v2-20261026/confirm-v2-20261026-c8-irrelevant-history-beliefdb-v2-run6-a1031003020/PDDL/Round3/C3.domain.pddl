(define (domain blocks-cranes-c3)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane)
  (:predicates
    (clear ?b - block)
    (flagged ?t - table)
    (handempty ?c - crane)
    (heavy ?b - block)
    (heavy-capable ?c - crane)
    (marked ?b - block)
    (on ?b1 - block ?b2 - block)
    (ontable ?b - block ?t - table)
    (sealed ?b - block)
    (table-full ?t - table)
    (holding ?c - crane ?b - block)
  )

  (:action pick-up-from-table-light
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (clear ?b) (ontable ?b ?t) (handempty ?c) (not (heavy ?b)) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (not (ontable ?b ?t)) (not (clear ?b)) (not (handempty ?c)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-from-table-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (clear ?b) (ontable ?b ?t) (handempty ?c) (heavy ?b) (heavy-capable ?c) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (not (ontable ?b ?t)) (not (clear ?b)) (not (handempty ?c)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-from-block-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (clear ?b) (on ?b ?under) (handempty ?c) (not (heavy ?b)))
    :effect (and (not (on ?b ?under)) (not (clear ?b)) (not (handempty ?c)) (holding ?c ?b) (clear ?under))
  )

  (:action pick-up-from-block-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (clear ?b) (on ?b ?under) (handempty ?c) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (on ?b ?under)) (not (clear ?b)) (not (handempty ?c)) (holding ?c ?b) (clear ?under))
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (not (holding ?c ?b)) (handempty ?c) (clear ?b) (ontable ?b ?t) (table-full ?t))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (marked ?under)) (not (sealed ?b)))
    :effect (and (not (holding ?c ?b)) (handempty ?c) (clear ?b) (not (clear ?under)) (on ?b ?under))
  )
)
