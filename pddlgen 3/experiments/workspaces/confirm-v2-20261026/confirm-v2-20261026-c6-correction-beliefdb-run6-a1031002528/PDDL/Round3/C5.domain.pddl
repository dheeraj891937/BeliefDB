(define (domain blocksworld-crane-c5-refined)
  (:requirements :strips :typing :negative-preconditions)
  (:types block crane table)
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

  (:action pick-up-light-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (clear ?b) (ontable ?b ?t) (handempty ?c) (not (flagged ?t)) (not (heavy ?b)) (not (sealed ?b)))
    :effect (and (not (ontable ?b ?t)) (not (clear ?b)) (not (handempty ?c)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (clear ?b) (ontable ?b ?t) (handempty ?c) (not (flagged ?t)) (heavy ?b) (heavy-capable ?c) (not (sealed ?b)))
    :effect (and (not (ontable ?b ?t)) (not (clear ?b)) (not (handempty ?c)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-light-from-block
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (clear ?b) (on ?b ?under) (handempty ?c) (not (heavy ?b)) (not (sealed ?b)))
    :effect (and (not (on ?b ?under)) (not (clear ?b)) (not (handempty ?c)) (holding ?c ?b) (clear ?under))
  )

  (:action pick-up-heavy-from-block
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (clear ?b) (on ?b ?under) (handempty ?c) (heavy ?b) (heavy-capable ?c) (not (sealed ?b)))
    :effect (and (not (on ?b ?under)) (not (clear ?b)) (not (handempty ?c)) (holding ?c ?b) (clear ?under))
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)) (not (flagged ?t)))
    :effect (and (not (holding ?c ?b)) (handempty ?c) (clear ?b) (ontable ?b ?t))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (marked ?under)) (not (sealed ?under)))
    :effect (and (not (holding ?c ?b)) (handempty ?c) (clear ?b) (not (clear ?under)) (on ?b ?under))
  )
)
