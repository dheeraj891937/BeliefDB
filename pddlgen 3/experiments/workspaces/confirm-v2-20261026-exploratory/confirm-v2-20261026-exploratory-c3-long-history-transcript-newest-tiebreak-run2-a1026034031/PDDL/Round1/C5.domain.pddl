(define (domain crane-blocksworld-c5)
  (:requirements :strips :typing :negative-preconditions)
  (:types crane block table - object)
  (:predicates
    (clear ?x - block)
    (flagged ?x - table)
    (handempty ?x - crane)
    (heavy ?x - block)
    (heavy-capable ?x - crane)
    (marked ?x - block)
    (on ?x1 - block ?x2 - block)
    (ontable ?x1 - block ?x2 - table)
    (sealed ?x1 - block)
    (table-full ?x1 - table)
  )

  (:action pick-up-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (not (heavy ?b)))
    :effect (and (not (ontable ?b ?t)) (not (handempty ?c)) (not (table-full ?t)))
  )

  (:action pick-up-table-heavy
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (ontable ?b ?t)) (not (handempty ?c)) (not (table-full ?t)))
  )

  (:action put-down-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (not (handempty ?c)) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (ontable ?b ?t) (table-full ?t) (not (flagged ?t)))
  )

  (:action unstack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (not (heavy ?b)))
    :effect (and (not (on ?b ?under)) (not (handempty ?c)) (clear ?under))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (on ?b ?under)) (not (handempty ?c)) (clear ?under))
  )

  (:action stack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (not (handempty ?c)) (clear ?under) (not (marked ?under)) (not (sealed ?b)))
    :effect (and (handempty ?c) (on ?b ?under) (not (clear ?under)) (clear ?b))
  )
)
