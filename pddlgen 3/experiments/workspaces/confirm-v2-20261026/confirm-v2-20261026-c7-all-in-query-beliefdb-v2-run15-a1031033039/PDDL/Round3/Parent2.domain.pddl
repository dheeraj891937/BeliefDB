(define (domain crane-blocksworld-c6-tableflag)
  (:requirements :strips :typing :negative-preconditions)
  (:types crane block table - object)
  (:predicates
    (clear ?x1 - block)
    (flagged ?x1 - table)
    (handempty ?x1 - crane)
    (heavy ?x1 - block)
    (heavy-capable ?x1 - crane)
    (marked ?x1 - block)
    (on ?x1 - block ?x2 - block)
    (ontable ?x1 - block ?x2 - table)
    (sealed ?x1 - block)
    (table-full ?x1 - table)
    (holding ?c - crane ?b - block)
  )

  (:action pick-up-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action unstack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (not (heavy ?b1)))
    :effect (and (not (handempty ?c)) (not (on ?b1 ?b2)) (holding ?c ?b1) (clear ?b2))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2) (heavy ?b1) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (on ?b1 ?b2)) (holding ?c ?b1) (clear ?b2))
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (ontable ?b ?t) (clear ?b) (not (holding ?c ?b)) (table-full ?t))
  )

  (:action stack-on-table-block
    :parameters (?c - crane ?b1 - block ?b2 - block ?t - table)
    :precondition (and (holding ?c ?b1) (clear ?b2) (ontable ?b2 ?t) (not (flagged ?t)) (not (marked ?b2)) (not (sealed ?b1)))
    :effect (and (handempty ?c) (on ?b1 ?b2) (clear ?b1) (not (clear ?b2)) (not (holding ?c ?b1)))
  )

  (:action stack-on-stack-block
    :parameters (?c - crane ?b1 - block ?b2 - block ?b3 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (on ?b2 ?b3) (not (marked ?b2)) (not (sealed ?b1)))
    :effect (and (handempty ?c) (on ?b1 ?b2) (clear ?b1) (not (clear ?b2)) (not (holding ?c ?b1)))
  )
)
