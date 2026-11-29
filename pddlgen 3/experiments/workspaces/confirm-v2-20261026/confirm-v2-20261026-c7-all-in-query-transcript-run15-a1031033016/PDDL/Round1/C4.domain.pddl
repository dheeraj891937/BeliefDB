(define (domain crane-blocks-direct-move)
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

  (:action move-table-to-table-light
    :parameters (?c - crane ?b - block ?from - table ?to - table)
    :precondition (and (clear ?b) (ontable ?b ?from) (handempty ?c) (not (flagged ?from)) (not (flagged ?to)) (not (table-full ?to)) (not (heavy ?b)))
    :effect (and (not (ontable ?b ?from)) (ontable ?b ?to) (not (table-full ?from)) (table-full ?to))
  )

  (:action move-table-to-table-heavy
    :parameters (?c - crane ?b - block ?from - table ?to - table)
    :precondition (and (clear ?b) (ontable ?b ?from) (handempty ?c) (not (flagged ?from)) (not (flagged ?to)) (not (table-full ?to)) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (ontable ?b ?from)) (ontable ?b ?to) (not (table-full ?from)) (table-full ?to))
  )

  (:action unstack-light
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (clear ?b) (on ?b ?under) (handempty ?c) (not (heavy ?b)))
    :effect (and (holding ?c ?b) (clear ?under) (not (clear ?b)) (not (handempty ?c)) (not (on ?b ?under)))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (clear ?b) (on ?b ?under) (handempty ?c) (heavy ?b) (heavy-capable ?c))
    :effect (and (holding ?c ?b) (clear ?under) (not (clear ?b)) (not (handempty ?c)) (not (on ?b ?under)))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (marked ?under)) (not (sealed ?b)))
    :effect (and (not (holding ?c ?b)) (not (clear ?under)) (handempty ?c) (clear ?b) (on ?b ?under))
  )

  (:action put-down
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (not (holding ?c ?b)) (handempty ?c) (clear ?b) (ontable ?b ?t) (table-full ?t))
  )
)
