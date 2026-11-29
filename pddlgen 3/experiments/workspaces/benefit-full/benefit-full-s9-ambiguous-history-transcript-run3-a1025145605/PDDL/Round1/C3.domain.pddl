(define (domain blocksworld-c3)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane - object)
  (:predicates
    (clear ?x - block)
    (flagged ?x - table)
    (handempty ?x - crane)
    (heavy ?x - block)
    (heavy-capable ?x - crane)
    (marked ?x - block)
    (on ?x1 ?x2 - block)
    (ontable ?x1 - block ?x2 - table)
    (sealed ?x1 - block)
    (table-full ?x1 - table)
    (holding ?c - crane ?b - block)
  )

  (:action pick-up-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (or (not (heavy ?b)) (heavy-capable ?c)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action put-down-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)) (or (not (heavy ?b)) (not (flagged ?t))))
    :effect (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (holding ?c ?b)))
  )

  (:action unstack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (or (not (heavy ?b1)) (heavy-capable ?c)))
    :effect (and (not (handempty ?c)) (not (clear ?b1)) (not (on ?b1 ?b2)) (holding ?c ?b1) (clear ?b2))
  )

  (:action stack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (marked ?b2)) (not (sealed ?b1)))
    :effect (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (not (holding ?c ?b1)) (not (clear ?b2)))
  )
)
